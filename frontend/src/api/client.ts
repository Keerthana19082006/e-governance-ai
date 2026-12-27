import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { supabase } from '../lib/supabase';

const configuredApiUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
export const API_BASE_URL = (
  (configuredApiUrl || (import.meta.env.PROD ? '/api' : 'http://127.0.0.1:8000/api')).replace(
    /\/+$/,
    ''
  ) || '/api'
);

export const AUTH_TOKEN_KEY = 'egov_auth_token';
export const REFRESH_TOKEN_KEY = 'egov_refresh_token';
export const AUTH_MODE_KEY = 'egov_auth_mode';
export const CHAT_SESSION_KEY = 'egov_chat_session';

export type AuthMode = 'local' | 'supabase';

export interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export function getAuthMode(): AuthMode | null {
  const mode = localStorage.getItem(AUTH_MODE_KEY);
  return mode === 'local' || mode === 'supabase' ? mode : null;
}

export function getStoredAccessToken(): string | null {
  return localStorage.getItem(AUTH_TOKEN_KEY);
}

export function getStoredRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setStoredTokens(
  accessToken: string,
  refreshToken?: string | null,
  mode?: AuthMode
): void {
  localStorage.setItem(AUTH_TOKEN_KEY, accessToken);
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
  if (mode) {
    localStorage.setItem(AUTH_MODE_KEY, mode);
    if (mode === 'supabase') {
      localStorage.removeItem(REFRESH_TOKEN_KEY);
    }
  }
}

export function clearStoredTokens(): void {
  localStorage.removeItem(AUTH_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(AUTH_MODE_KEY);
}

export function getApiErrorMessage(
  error: unknown,
  fallback = 'Request failed. Please try again.'
): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      if (error.code === 'ECONNABORTED') {
        return 'Request timed out. Please verify the backend server is running.';
      }
      return 'Unable to reach the server. Please check your connection.';
    }

    const { status, data } = error.response as {
      status: number;
      data?: { detail?: unknown; message?: string; requestId?: unknown };
    };

    let serverMessage = '';
    if (typeof data?.detail === 'string' && data.detail.trim()) {
      serverMessage = data.detail.trim();
    } else if (Array.isArray(data?.detail) && data.detail.length > 0) {
      const first = data.detail[0] as { msg?: string } | undefined;
      if (first?.msg && typeof first.msg === 'string') {
        serverMessage = first.msg.trim();
      }
    } else if (typeof data?.message === 'string' && data.message.trim()) {
      serverMessage = data.message.trim();
    }

    const requestId =
      typeof data?.requestId === 'string' && /^[A-Za-z0-9_-]{4,64}$/.test(data.requestId)
        ? data.requestId
        : null;

    if (status === 401) {
      return serverMessage || 'Authentication failed or session expired. Please sign in again.';
    }
    if (status === 403) {
      return serverMessage || 'Access denied. You do not have permission for this action.';
    }
    if (status === 422) {
      return serverMessage || 'Submitted data failed validation. Please verify your input.';
    }
    if (status === 503) {
      const base =
        serverMessage ||
        'AI assistance service is temporarily unavailable. Please try again shortly.';
      return requestId ? `${base} (Ref: ${requestId})` : base;
    }
    if (status >= 500) {
      const base = serverMessage || 'An internal server error occurred.';
      return requestId ? `${base} (Ref: ${requestId})` : base;
    }

    if (serverMessage) {
      return serverMessage;
    }
  }
  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }
  return fallback;
}

export const DEFAULT_API_TIMEOUT_MS = 30000;
// Must exceed backend AI_TOTAL_DEADLINE_SECONDS (16s) + worst-case DB RAG/persistence latency (~6s)
export const AI_CHAT_TIMEOUT_MS = 30000;

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: DEFAULT_API_TIMEOUT_MS,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

let activeRefreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  if (activeRefreshPromise) {
    return activeRefreshPromise;
  }

  activeRefreshPromise = (async () => {
    try {
      const mode = getAuthMode();
      if (mode === 'supabase' && supabase) {
        const { data, error } = await supabase.auth.refreshSession();
        if (!error && data.session?.access_token) {
          setStoredTokens(data.session.access_token, null, 'supabase');
          return data.session.access_token;
        }
        return null;
      }

      const refreshToken = getStoredRefreshToken();
      if (!refreshToken) {
        return null;
      }

      const response = await axios.post<{ accessToken: string; refreshToken: string }>(
        `${API_BASE_URL}/auth/refresh`,
        { refreshToken },
        {
          headers: { 'Content-Type': 'application/json' },
          timeout: 10000,
        }
      );

      if (response.data?.accessToken) {
        setStoredTokens(response.data.accessToken, response.data.refreshToken, 'local');
        return response.data.accessToken;
      }
      return null;
    } catch {
      return null;
    } finally {
      activeRefreshPromise = null;
    }
  })();

  return activeRefreshPromise;
}

// Request interceptor: inject Supabase or backend Bearer access token
apiClient.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    let token = getStoredAccessToken();
    if (supabase && getAuthMode() === 'supabase') {
      const { data } = await supabase.auth.getSession();
      if (data.session?.access_token) {
        token = data.session.access_token;
        setStoredTokens(token, null, 'supabase');
      }
    }
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: transparent single-flight token refresh on 401
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as RetryableRequestConfig | undefined;
    const reqUrl = originalRequest?.url || '';
    const isAuthEndpoint =
      reqUrl.includes('/auth/login') ||
      reqUrl.includes('/auth/register') ||
      reqUrl.includes('/auth/refresh');

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !isAuthEndpoint
    ) {
      originalRequest._retry = true;
      const newToken = await refreshAccessToken();
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(originalRequest);
      }

      clearStoredTokens();
      window.dispatchEvent(new CustomEvent('egov:auth-expired'));
    }

    return Promise.reject(error);
  }
);

export default apiClient;

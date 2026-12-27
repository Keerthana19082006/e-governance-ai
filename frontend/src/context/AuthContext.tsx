import React, { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import apiClient, {
  clearStoredTokens,
  getApiErrorMessage,
  getAuthMode,
  getStoredAccessToken,
  getStoredRefreshToken,
  setStoredTokens,
} from '../api/client';
import { isSupabaseConfigured, supabase } from '../lib/supabase';
import { User } from '../types';
import {
  AuthActionResult,
  AuthContext,
  ProfileUpdatePayload,
} from './useAuth';

interface BackendAuthResponse {
  user: User;
  token: string;
  refreshToken?: string;
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const clearSessionState = useCallback(() => {
    setUser(null);
    setToken(null);
    clearStoredTokens();
  }, []);

  const fetchAuthenticatedUser = useCallback(async (accessToken: string): Promise<User> => {
    const response = await apiClient.get<User>('/auth/me', {
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    return response.data;
  }, []);

  const syncSupabaseSession = useCallback(
    async (accessToken: string, overrides?: { name?: string; state?: string; phone?: string }): Promise<User> => {
      const response = await apiClient.post<User>(
        '/auth/supabase/sync',
        overrides || {},
        { headers: { Authorization: `Bearer ${accessToken}` } }
      );
      return response.data;
    },
    []
  );

  useEffect(() => {
    let active = true;

    const handleAuthExpired = () => {
      if (active) {
        clearSessionState();
      }
    };
    window.addEventListener('egov:auth-expired', handleAuthExpired);

    const hydrate = async () => {
      try {
        if (window.location.pathname.replace(/\/+$/, '') === '/auth/callback') {
          return;
        }

        const mode = getAuthMode();
        if (supabase && (mode === 'supabase' || (!mode && !getStoredAccessToken()))) {
          const { data } = await supabase.auth.getSession();
          const sbToken = data.session?.access_token;
          if (sbToken) {
            setStoredTokens(sbToken, null, 'supabase');
            const verifiedUser = await fetchAuthenticatedUser(sbToken);
            if (active) {
              setToken(sbToken);
              setUser(verifiedUser);
            }
            return;
          }
        }

        const storedToken = getStoredAccessToken();
        if (storedToken) {
          const verifiedUser = await fetchAuthenticatedUser(storedToken);
          if (active) {
            setToken(getStoredAccessToken() || storedToken);
            setUser(verifiedUser);
          }
        }
      } catch {
        if (active) {
          clearSessionState();
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    };

    hydrate();

    const authSubscription = supabase
      ? supabase.auth.onAuthStateChange(async (event, session) => {
          if (!active) return;

          if (event === 'SIGNED_OUT') {
            if (getAuthMode() !== 'local') {
              clearSessionState();
            }
            return;
          }

          if (!session?.access_token) {
            return;
          }

          if (event === 'TOKEN_REFRESHED' || event === 'USER_UPDATED') {
            setStoredTokens(session.access_token, null, 'supabase');
            setToken(session.access_token);
            return;
          }

          if (event === 'SIGNED_IN') {
            if (window.location.pathname.replace(/\/+$/, '') === '/auth/callback') {
              return;
            }
            setStoredTokens(session.access_token, null, 'supabase');
            setToken(session.access_token);
            try {
              const verifiedUser = await fetchAuthenticatedUser(session.access_token);
              if (active) {
                setUser(verifiedUser);
              }
            } catch {
              // Handled by caller / interceptor
            }
          }
        })
      : null;

    return () => {
      active = false;
      window.removeEventListener('egov:auth-expired', handleAuthExpired);
      authSubscription?.data.subscription.unsubscribe();
    };
  }, [clearSessionState, fetchAuthenticatedUser, syncSupabaseSession]);

  const login = async (email: string, password: string): Promise<AuthActionResult> => {
    setIsLoading(true);
    try {
      try {
        const response = await apiClient.post<BackendAuthResponse>('/auth/login', {
          email: email.trim(),
          password,
        });
        const { user: authUser, token: accessToken, refreshToken } = response.data;
        setStoredTokens(accessToken, refreshToken, 'local');
        setToken(accessToken);
        setUser(authUser);
        return { success: true, user: authUser };
      } catch (backendErr) {
        const status = axios.isAxiosError(backendErr) ? backendErr.response?.status : undefined;
        // Fallback to Supabase password auth ONLY when backend returned 401 (e.g. Supabase-native user)
        if (status === 401 && supabase) {
          const { data, error } = await supabase.auth.signInWithPassword({
            email: email.trim(),
            password,
          });
          if (!error && data.session?.access_token) {
            setStoredTokens(data.session.access_token, null, 'supabase');
            const syncedUser = await syncSupabaseSession(data.session.access_token);
            setToken(data.session.access_token);
            setUser(syncedUser);
            return { success: true, user: syncedUser };
          }
        }
        throw backendErr;
      }
    } catch (err) {
      return {
        success: false,
        error: getApiErrorMessage(err, 'Invalid email or password.'),
      };
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (
    name: string,
    email: string,
    password: string,
    state?: string,
    phone?: string
  ): Promise<AuthActionResult> => {
    setIsLoading(true);
    try {
      const response = await apiClient.post<BackendAuthResponse>('/auth/register', {
        name: name.trim(),
        email: email.trim(),
        password,
        state: state?.trim() || undefined,
        phone: phone?.trim() || undefined,
      });
      const { user: createdUser, token: accessToken, refreshToken } = response.data;
      setStoredTokens(accessToken, refreshToken, 'local');
      setToken(accessToken);
      setUser(createdUser);
      return { success: true, user: createdUser };
    } catch (err) {
      return {
        success: false,
        error: getApiErrorMessage(err, 'Registration could not be completed.'),
      };
    } finally {
      setIsLoading(false);
    }
  };

  const signInWithGoogle = useCallback(async (): Promise<void> => {
    if (!supabase) {
      throw new Error(
        'Google OAuth requires Supabase configuration (VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY).'
      );
    }
    const { error } = await supabase.auth.signInWithOAuth({
      provider: 'google',
      options: {
        redirectTo: `${window.location.origin}/auth/callback`,
        queryParams: {
          prompt: 'select_account',
        },
      },
    });
    if (error) {
      throw new Error(error.message);
    }
  }, []);

  const completeOAuthCallback = useCallback(async (): Promise<AuthActionResult> => {
    if (!supabase) {
      setIsLoading(false);
      return {
        success: false,
        error: 'Supabase Auth is not configured in frontend environment.',
      };
    }
    setIsLoading(true);
    try {
      const searchParams = new URLSearchParams(window.location.search);
      const hashParams = new URLSearchParams(window.location.hash.replace(/^#/, ''));

      const oauthError = searchParams.get('error') || hashParams.get('error');
      const oauthErrorDescription =
        searchParams.get('error_description') || hashParams.get('error_description');

      if (oauthError) {
        clearSessionState();
        if (oauthError === 'access_denied') {
          return {
            success: false,
            error: 'Google sign-in was cancelled. You can try again whenever you are ready.',
          };
        }
        return {
          success: false,
          error: oauthErrorDescription || `Google authentication failed (${oauthError}).`,
        };
      }

      let { data, error } = await supabase.auth.getSession();
      if (!data.session?.access_token) {
        const authCode = searchParams.get('code');
        if (authCode) {
          const exchanged = await supabase.auth.exchangeCodeForSession(authCode);
          data = exchanged.data;
          error = exchanged.error;
        }
      }

      if (error || !data.session?.access_token) {
        clearSessionState();
        return {
          success: false,
          error: error?.message || 'OAuth session could not be established.',
        };
      }

      setStoredTokens(data.session.access_token, null, 'supabase');
      const syncedUser = await syncSupabaseSession(data.session.access_token);
      setToken(data.session.access_token);
      setUser(syncedUser);

      if (window.location.search || window.location.hash) {
        window.history.replaceState({}, document.title, window.location.pathname);
      }

      return { success: true, user: syncedUser };
    } catch (err) {
      clearSessionState();
      if (supabase) {
        await supabase.auth.signOut().catch(() => undefined);
      }
      return {
        success: false,
        error: getApiErrorMessage(err, 'Failed to synchronize Google account.'),
      };
    } finally {
      setIsLoading(false);
    }
  }, [clearSessionState, syncSupabaseSession]);

  const logout = async (): Promise<void> => {
    try {
      const currentToken = getStoredAccessToken();
      const refreshToken = getStoredRefreshToken();
      const mode = getAuthMode();
      if (currentToken) {
        await apiClient
          .post('/auth/logout', { refreshToken: mode === 'local' ? refreshToken : undefined })
          .catch(() => undefined);
      }
      if (supabase && mode !== 'local') {
        await supabase.auth.signOut().catch(() => undefined);
      }
    } finally {
      clearSessionState();
    }
  };

  const refreshUser = async (): Promise<User | null> => {
    const activeToken = getStoredAccessToken();
    if (!activeToken) return null;
    const freshUser = await fetchAuthenticatedUser(activeToken);
    setUser(freshUser);
    return freshUser;
  };

  const updateProfile = async (payload: ProfileUpdatePayload): Promise<User> => {
    const response = await apiClient.put<User>('/users/me', payload);
    setUser(response.data);
    return response.data;
  };

  const toggleSaveService = async (serviceId: string): Promise<boolean> => {
    if (!user) {
      throw new Error('Authentication required to bookmark services.');
    }
    const currentlySaved = user.savedServiceIds.includes(serviceId);
    const response = currentlySaved
      ? await apiClient.delete<{ savedServiceIds: string[] }>(`/users/saved-services/${serviceId}`)
      : await apiClient.post<{ savedServiceIds: string[] }>(`/users/saved-services/${serviceId}`);

    const updatedUser: User = {
      ...user,
      savedServiceIds: response.data.savedServiceIds,
    };
    setUser(updatedUser);
    return !currentlySaved;
  };

  const isServiceSaved = (serviceId: string): boolean => {
    return user ? user.savedServiceIds.includes(serviceId) : false;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user && !!token,
        isLoading,
        isSupabaseEnabled: isSupabaseConfigured,
        login,
        register,
        signInWithGoogle,
        completeOAuthCallback,
        logout,
        refreshUser,
        updateProfile,
        toggleSaveService,
        isServiceSaved,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

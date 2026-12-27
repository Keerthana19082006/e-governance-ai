import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import apiClient from '../api/client';
import ProtectedRoute from '../components/ProtectedRoute';
import { AuthProvider } from '../context/AuthContext';
import { useAuth } from '../context/useAuth';
import { ToastProvider } from '../context/ToastContext';
import { supabase } from '../lib/supabase';
import AuthCallbackPage from '../pages/Auth/AuthCallbackPage';

const AuthHarness = () => {
  const { user, isAuthenticated, login, register, signInWithGoogle, logout } = useAuth();
  return (
    <div>
      <div data-testid="auth-state">{isAuthenticated ? 'authenticated' : 'anonymous'}</div>
      <div data-testid="auth-role">{user?.role || 'none'}</div>
      <button onClick={() => void login('admin@fake.com', 'wrong')}>Try Login</button>
      <button onClick={() => void register('Citizen One', 'c1@example.com', 'StrongPass1!')}>
        Try Register
      </button>
      <button
        onClick={() => {
          void signInWithGoogle().catch((e: Error) => {
            const el = document.getElementById('google-err');
            if (el) el.textContent = e.message;
          });
        }}
      >
        Google Auth
      </button>
      <button onClick={() => void logout()}>Sign Out</button>
      <div id="google-err" />
    </div>
  );
};

describe('AuthContext and ProtectedRoute security', () => {
  it('never grants admin from email substring alone and delegates login to backend API', async () => {
    const postSpy = vi.spyOn(apiClient, 'post').mockResolvedValueOnce({
      data: {
        user: {
          id: 'u-1',
          name: 'Regular Citizen',
          email: 'admin@fake.com',
          role: 'citizen',
          savedServiceIds: [],
          createdAt: '2026-01-01T00:00:00Z',
        },
        token: 'real-jwt-token',
        refreshToken: 'real-refresh-token',
      },
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthProvider>
          <AuthHarness />
        </AuthProvider>
      </MemoryRouter>
    );

    await user.click(screen.getByText('Try Login'));

    await waitFor(() => {
      expect(screen.getByTestId('auth-state')).toHaveTextContent('authenticated');
      expect(screen.getByTestId('auth-role')).toHaveTextContent('citizen');
    });

    expect(postSpy).toHaveBeenCalledWith('/auth/login', {
      email: 'admin@fake.com',
      password: 'wrong',
    });
  });

  it('sends registration without any role privilege parameter and revokes session on logout', async () => {
    const postSpy = vi
      .spyOn(apiClient, 'post')
      .mockResolvedValueOnce({
        data: {
          user: {
            id: 'u-2',
            name: 'Citizen One',
            email: 'c1@example.com',
            role: 'citizen',
            savedServiceIds: [],
            createdAt: '2026-01-01T00:00:00Z',
          },
          token: 'tok-2',
          refreshToken: 'ref-2',
        },
      })
      .mockResolvedValueOnce({ data: { status: 'success' } });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthProvider>
          <AuthHarness />
        </AuthProvider>
      </MemoryRouter>
    );

    await user.click(screen.getByText('Try Register'));
    await waitFor(() => expect(screen.getByTestId('auth-state')).toHaveTextContent('authenticated'));

    const registerPayload = postSpy.mock.calls[0][1] as Record<string, unknown>;
    expect(registerPayload.role).toBeUndefined();

    await user.click(screen.getByText('Sign Out'));
    await waitFor(() => expect(screen.getByTestId('auth-state')).toHaveTextContent('anonymous'));
    expect(localStorage.getItem('egov_auth_token')).toBeNull();
    expect(localStorage.getItem('egov_auth_mode')).toBeNull();
  });

  it('triggers Supabase Google OAuth PKCE redirect cleanly or surfaces error', async () => {
    const user = userEvent.setup();
    if (supabase) {
      const oauthSpy = vi
        .spyOn(supabase.auth, 'signInWithOAuth')
        .mockResolvedValueOnce({
          data: { provider: 'google', url: 'https://accounts.google.com/o/oauth2/v2/auth' },
          error: null,
        } as never)
        .mockResolvedValueOnce({
          data: { provider: 'google', url: null },
          error: { message: 'Unsupported provider: provider is not enabled' },
        } as never);

      render(
        <MemoryRouter>
          <AuthProvider>
            <AuthHarness />
          </AuthProvider>
        </MemoryRouter>
      );

      await user.click(screen.getByText('Google Auth'));
      await waitFor(() => {
        expect(oauthSpy).toHaveBeenCalledWith({
          provider: 'google',
          options: {
            redirectTo: `${window.location.origin}/auth/callback`,
            queryParams: { prompt: 'select_account' },
          },
        });
      });

      await user.click(screen.getByText('Google Auth'));
      await waitFor(() => {
        expect(document.getElementById('google-err')?.textContent).toContain('Unsupported provider');
      });
    } else {
      render(
        <MemoryRouter>
          <AuthProvider>
            <AuthHarness />
          </AuthProvider>
        </MemoryRouter>
      );

      await user.click(screen.getByText('Google Auth'));
      await waitFor(() => {
        expect(document.getElementById('google-err')?.textContent).toContain('Supabase configuration');
      });
    }
  });

  it('renders clear error on OAuth cancellation callback (?error=access_denied)', async () => {
    window.history.pushState({}, '', '/auth/callback?error=access_denied&error_description=User%20cancelled');
    try {
      render(
        <MemoryRouter initialEntries={['/auth/callback']}>
          <AuthProvider>
            <ToastProvider>
              <Routes>
                <Route path="/auth/callback" element={<AuthCallbackPage />} />
                <Route path="/login" element={<div>Login Page</div>} />
              </Routes>
            </ToastProvider>
          </AuthProvider>
        </MemoryRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Authentication Failed')).toBeInTheDocument();
        expect(screen.getAllByText(/Google sign-in was cancelled/i).length).toBeGreaterThan(0);
      });
    } finally {
      window.history.pushState({}, '', '/');
    }
  });

  it('completes Google OAuth PKCE callback sync and redirects returning user by role', async () => {
    if (!supabase) return;
    window.history.pushState({}, '', '/auth/callback?code=pkce-test-code');
    try {
      vi.spyOn(supabase.auth, 'getSession').mockResolvedValueOnce({
        data: { session: null },
        error: null,
      } as never);
      vi.spyOn(supabase.auth, 'exchangeCodeForSession').mockResolvedValueOnce({
        data: {
          session: {
            access_token: 'supabase-google-jwt',
            refresh_token: 'sb-refresh-token',
          },
          user: { id: 'sb-1', email: 'google.user@gmail.com' },
        },
        error: null,
      } as never);
      const syncSpy = vi.spyOn(apiClient, 'post').mockResolvedValueOnce({
        data: {
          id: 'usr-google-1',
          name: 'Google Citizen',
          email: 'google.user@gmail.com',
          role: 'citizen',
          authProvider: 'google',
          savedServiceIds: [],
          createdAt: '2026-01-01T00:00:00Z',
        },
      });

      render(
        <MemoryRouter initialEntries={['/auth/callback']}>
          <AuthProvider>
            <ToastProvider>
              <Routes>
                <Route path="/auth/callback" element={<AuthCallbackPage />} />
                <Route path="/profile" element={<div>Synced Google Profile Page</div>} />
              </Routes>
            </ToastProvider>
          </AuthProvider>
        </MemoryRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Synced Google Profile Page')).toBeInTheDocument();
      });
      expect(syncSpy).toHaveBeenCalledTimes(1);
      expect(syncSpy.mock.calls[0][0]).toBe('/auth/supabase/sync');
      expect(localStorage.getItem('egov_auth_mode')).toBe('supabase');
      expect(localStorage.getItem('egov_refresh_token')).toBeNull();
    } finally {
      window.history.pushState({}, '', '/');
    }
  });

  it('surfaces backend 500 or 401 error clearly on OAuth callback failure without faking session', async () => {
    if (!supabase) return;
    window.history.pushState({}, '', '/auth/callback?code=pkce-fail-code');
    try {
      vi.spyOn(supabase.auth, 'getSession').mockResolvedValueOnce({
        data: {
          session: {
            access_token: 'supabase-google-jwt',
            refresh_token: 'sb-refresh-token',
          },
        },
        error: null,
      } as never);
      vi.spyOn(supabase.auth, 'signOut').mockResolvedValueOnce({ error: null } as never);
      vi.spyOn(apiClient, 'post').mockRejectedValueOnce(
        Object.assign(new Error('Request failed with status code 500'), {
          isAxiosError: true,
          response: {
            status: 500,
            data: {
              detail: 'An internal server error occurred.',
              requestId: 'sync500ref',
            },
          },
        })
      );

      render(
        <MemoryRouter initialEntries={['/auth/callback']}>
          <AuthProvider>
            <ToastProvider>
              <Routes>
                <Route path="/auth/callback" element={<AuthCallbackPage />} />
                <Route path="/login" element={<div>Login Page</div>} />
              </Routes>
            </ToastProvider>
          </AuthProvider>
        </MemoryRouter>
      );

      await waitFor(() => {
        expect(screen.getByText('Authentication Failed')).toBeInTheDocument();
        expect(
          screen.getAllByText(/An internal server error occurred\. \(Ref: sync500ref\)/i).length
        ).toBeGreaterThan(0);
      });
      expect(localStorage.getItem('egov_auth_token')).toBeNull();
    } finally {
      window.history.pushState({}, '', '/');
    }
  });

  it('blocks citizen users from admin ProtectedRoute using server /auth/me identity', async () => {
    localStorage.setItem('egov_auth_token', 'citizen-token');
    localStorage.setItem('egov_auth_mode', 'local');
    vi.spyOn(apiClient, 'get').mockResolvedValueOnce({
      data: {
        id: 'u-cit',
        name: 'Citizen',
        email: 'citizen@egov.gov.in',
        role: 'citizen',
        savedServiceIds: [],
        createdAt: '2026-01-01T00:00:00Z',
      },
    });

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <Routes>
            <Route
              path="/admin"
              element={
                <ProtectedRoute requiredRole="admin">
                  <div>Secret Admin Panel</div>
                </ProtectedRoute>
              }
            />
            <Route path="/profile" element={<div>Citizen Profile Redirect</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Citizen Profile Redirect')).toBeInTheDocument();
    });
    expect(screen.queryByText('Secret Admin Panel')).not.toBeInTheDocument();
  });
});

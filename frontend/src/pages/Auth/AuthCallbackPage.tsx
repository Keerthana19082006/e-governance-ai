import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle } from 'lucide-react';
import { AuthActionResult, useAuth } from '../../context/useAuth';
import { useToast } from '../../context/ToastContext';
import LoadingSpinner from '../../components/LoadingSpinner';

export const AuthCallbackPage: React.FC = () => {
  const { completeOAuthCallback } = useAuth();
  const { success, error: showError } = useToast();
  const navigate = useNavigate();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const oauthPromiseRef = useRef<Promise<AuthActionResult> | null>(null);

  useEffect(() => {
    let mounted = true;
    const finishOAuth = async () => {
      if (!oauthPromiseRef.current) {
        oauthPromiseRef.current = completeOAuthCallback();
      }
      const result = await oauthPromiseRef.current;
      if (!mounted) return;
      if (result.success && result.user) {
        success(`Welcome, ${result.user.name}!`);
        navigate(result.user.role === 'admin' ? '/admin' : '/profile', { replace: true });
      } else {
        const msg = result.error || 'Google authentication could not be verified.';
        setErrorMessage(msg);
        showError(msg);
      }
    };
    finishOAuth();
    return () => {
      mounted = false;
    };
  }, [completeOAuthCallback, navigate, success, showError]);

  if (errorMessage) {
    return (
      <div className="min-h-[70vh] flex items-center justify-center px-4">
        <div className="max-w-md w-full p-8 rounded-3xl bg-white dark:bg-navy-900 border border-rose-200 dark:border-rose-800 shadow-civic text-center space-y-4">
          <AlertCircle className="w-10 h-10 text-rose-500 mx-auto" />
          <h1 className="text-lg font-extrabold text-navy-900 dark:text-white">
            Authentication Failed
          </h1>
          <p className="text-xs text-slate-600 dark:text-slate-300">{errorMessage}</p>
          <div className="flex items-center justify-center gap-3 pt-1">
            <Link
              to="/login"
              className="inline-block px-5 py-2.5 bg-teal hover:bg-teal-600 text-white text-xs font-bold rounded-xl transition-colors"
            >
              Return to Sign In
            </Link>
            <Link
              to="/"
              className="inline-block px-5 py-2.5 border border-slate-200 dark:border-navy-700 text-slate-700 dark:text-slate-200 text-xs font-bold rounded-xl hover:bg-slate-50 dark:hover:bg-navy-800 transition-colors"
            >
              Go Home
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <LoadingSpinner message="Verifying Google OAuth session with backend..." size="lg" />
    </div>
  );
};

export default AuthCallbackPage;


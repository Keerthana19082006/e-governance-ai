import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, Mail, Lock, LogIn, Sparkles, User, Shield } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import FormInput from '../../components/FormInput';

const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

type LoginFormData = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const { t } = useTranslation();
  const { login } = useAuth();
  const { success, error } = useToast();
  const navigate = useNavigate();
  const location = useLocation();

  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: 'citizen@egov.gov.in',
      password: 'password123',
    },
  });

  const onSubmit = async (data: LoginFormData) => {
    setIsLoading(true);
    try {
      const isOk = await login(data.email);
      if (isOk) {
        success('Welcome back! Signed in securely.');
        const from = (location.state as any)?.from?.pathname || (data.email.includes('admin') ? '/admin' : '/profile');
        navigate(from, { replace: true });
      } else {
        error('Invalid login credentials. Please try again.');
      }
    } catch {
      error('An error occurred during authentication.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleFillDemo = (type: 'citizen' | 'admin') => {
    if (type === 'citizen') {
      setValue('email', 'citizen@egov.gov.in');
      setValue('password', 'citizen123');
    } else {
      setValue('email', 'admin@egov.gov.in');
      setValue('password', 'admin123');
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md bg-white dark:bg-navy-900 rounded-3xl border border-slate-200 dark:border-navy-700 shadow-civic-lg p-6 sm:p-8 space-y-6">
        {/* Header */}
        <div className="text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-navy-900 text-teal flex items-center justify-center mx-auto shadow-md border border-teal/30">
            <ShieldCheck className="w-7 h-7" />
          </div>
          <h1 className="text-xl sm:text-2xl font-extrabold text-navy-900 dark:text-white">
            {t('auth.loginTitle')}
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {t('auth.loginSubtitle')}
          </p>
        </div>

        {/* Demo Account Helpers */}
        <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-navy-950/70 border border-slate-200 dark:border-navy-800 space-y-2">
          <div className="flex items-center gap-1.5 text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
            <Sparkles className="w-3.5 h-3.5 text-gold" />
            <span>Instant Demo Logins</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => handleFillDemo('citizen')}
              className="py-1.5 px-2.5 rounded-xl bg-white dark:bg-navy-800 text-navy-900 dark:text-white border border-slate-200 dark:border-navy-700 text-xs font-semibold hover:border-teal flex items-center justify-center gap-1.5 transition-all"
            >
              <User className="w-3.5 h-3.5 text-teal" />
              <span>{t('auth.demoCitizen')}</span>
            </button>
            <button
              type="button"
              onClick={() => handleFillDemo('admin')}
              className="py-1.5 px-2.5 rounded-xl bg-white dark:bg-navy-800 text-navy-900 dark:text-white border border-slate-200 dark:border-navy-700 text-xs font-semibold hover:border-gold flex items-center justify-center gap-1.5 transition-all"
            >
              <Shield className="w-3.5 h-3.5 text-gold" />
              <span>{t('auth.demoAdmin')}</span>
            </button>
          </div>
        </div>

        {/* Login Form */}
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <FormInput
            label={t('auth.email')}
            type="email"
            placeholder="citizen@egov.gov.in"
            icon={<Mail className="w-4 h-4" />}
            error={errors.email?.message}
            {...register('email')}
          />

          <FormInput
            label={t('auth.password')}
            type="password"
            placeholder="••••••••"
            icon={<Lock className="w-4 h-4" />}
            error={errors.password?.message}
            {...register('password')}
          />

          <div className="flex items-center justify-between text-xs">
            <label className="flex items-center gap-2 text-slate-600 dark:text-slate-400 cursor-pointer">
              <input type="checkbox" className="rounded border-slate-300 text-teal focus:ring-teal" defaultChecked />
              <span>Remember me</span>
            </label>
            <Link
              to="/forgot-password"
              className="font-semibold text-teal hover:underline"
            >
              {t('auth.forgotPassword')}
            </Link>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-3 px-4 bg-teal hover:bg-teal-600 text-white font-bold text-sm rounded-xl shadow-teal-glow transition-all active:scale-95 flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <LogIn className="w-4 h-4" />
            <span>{isLoading ? 'Verifying...' : t('auth.signInButton')}</span>
          </button>
        </form>

        {/* Footer info */}
        <div className="pt-4 border-t border-slate-100 dark:border-navy-800 text-center text-xs text-slate-500">
          <span>{t('auth.noAccount')} </span>
          <Link to="/register" className="font-bold text-teal hover:underline">
            {t('auth.signUpButton')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;

import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  ShieldCheck,
  Menu,
  X,
  Moon,
  Sun,
  User as UserIcon,
  LogOut,
  Sparkles,
  MapPin,
  FileCheck2,
  Layers,
  LayoutDashboard
} from 'lucide-react';
import { useAuth } from '../context/useAuth';
import { useTheme } from '../context/ThemeContext';
import LanguageSelector from './LanguageSelector';

export const Navbar: React.FC = () => {
  const { t } = useTranslation();
  const { user, isAuthenticated, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = async () => {
    setMobileMenuOpen(false);
    navigate('/', { replace: true });
    await logout();
  };

  const navLinks = [
    { to: '/', label: t('nav.home') },
    { to: '/services', label: t('nav.services') },
    { to: '/documents', label: t('nav.documents') },
    { to: '/centers', label: t('nav.centers') },
    { to: '/chatbot', label: t('nav.assistant'), isHighlight: true },
  ];

  return (
    <header className="sticky top-0 z-40 w-full glass-nav transition-colors duration-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20">
          {/* Logo & Brand */}
          <Link
            to="/"
            className="flex items-center gap-3 group focus:outline-none focus:ring-2 focus:ring-teal rounded-xl p-1"
          >
            <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-navy-900 via-navy-800 to-navy-950 flex items-center justify-center text-teal shadow-md border border-teal/20 group-hover:border-teal/50 transition-all duration-300">
              <ShieldCheck className="w-6 h-6 text-teal group-hover:scale-110 transition-transform duration-300" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-lg sm:text-xl tracking-tight text-navy-900 dark:text-white">
                  e-Governance
                </span>
                <span className="px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider bg-teal/10 text-teal dark:bg-teal-900/40 dark:text-teal-300 rounded border border-teal/30">
                  Citizen
                </span>
              </div>
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 tracking-wide -mt-0.5">
                Assistance System
              </p>
            </div>
          </Link>

          {/* Desktop Nav Links */}
          <nav className="hidden md:flex items-center gap-1 lg:gap-2">
            {navLinks.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  `px-3 py-2 rounded-xl text-sm font-semibold transition-all duration-200 flex items-center gap-1.5 ${
                    isActive
                      ? 'text-teal dark:text-teal-300 bg-teal-50 dark:bg-teal-900/30'
                      : 'text-slate-600 dark:text-slate-300 hover:text-navy-900 dark:hover:text-white hover:bg-slate-100/70 dark:hover:bg-navy-800/60'
                  } ${
                    link.isHighlight
                      ? 'border border-teal/30 text-teal-700 dark:text-teal-300'
                      : ''
                  }`
                }
              >
                {link.isHighlight && <Sparkles className="w-3.5 h-3.5 text-teal animate-pulse" />}
                {link.label}
              </NavLink>
            ))}
          </nav>

          {/* Controls: Language, Theme, Auth */}
          <div className="hidden md:flex items-center gap-2.5">
            <LanguageSelector />

            {/* Dark Mode Toggle */}
            <button
              onClick={toggleTheme}
              className="p-2 text-slate-500 hover:text-navy-900 dark:text-slate-400 dark:hover:text-white bg-slate-100 dark:bg-navy-800 hover:bg-slate-200 dark:hover:bg-navy-700 rounded-xl transition-all"
              aria-label="Toggle Theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-gold" /> : <Moon className="w-4 h-4 text-slate-600" />}
            </button>

            {/* Auth Actions */}
            {isAuthenticated && user ? (
              <div className="flex items-center gap-2 pl-2 border-l border-slate-200 dark:border-navy-700">
                {user.role === 'admin' ? (
                  <Link
                    to="/admin"
                    className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-lg bg-gold/15 text-gold-700 dark:text-gold-300 border border-gold/40 hover:bg-gold/25 transition-all"
                  >
                    <LayoutDashboard className="w-3.5 h-3.5" />
                    <span>Admin</span>
                  </Link>
                ) : null}

                <Link
                  to="/profile"
                  className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-navy-800 hover:bg-mint-100 dark:hover:bg-navy-700 border border-slate-200 dark:border-navy-700 text-xs font-semibold text-navy-900 dark:text-white transition-all"
                >
                  <UserIcon className="w-3.5 h-3.5 text-teal" />
                  <span className="max-w-[100px] truncate">{user.name.split(' ')[0]}</span>
                </Link>

                <button
                  onClick={handleLogout}
                  className="p-2 text-slate-400 hover:text-rose-500 rounded-xl hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-all"
                  title={t('nav.logout')}
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2 pl-2 border-l border-slate-200 dark:border-navy-700">
                <Link
                  to="/login"
                  className="px-3.5 py-2 text-xs font-bold text-navy-800 dark:text-slate-200 hover:text-teal dark:hover:text-teal-300 transition-colors"
                >
                  {t('nav.login')}
                </Link>
                <Link
                  to="/register"
                  className="px-4 py-2 text-xs font-bold text-white bg-teal hover:bg-teal-600 rounded-xl shadow-sm hover:shadow-teal-glow transition-all active:scale-95"
                >
                  {t('nav.register')}
                </Link>
              </div>
            )}
          </div>

          {/* Mobile Menu Button */}
          <div className="flex md:hidden items-center gap-2">
            <LanguageSelector compact />
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
              aria-label="Toggle navigation menu"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Menu Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-slate-200 dark:border-navy-700 bg-white/95 dark:bg-navy-900/95 backdrop-blur-xl px-4 pt-2 pb-6 space-y-3 animate-in slide-in-from-top-4">
          <div className="grid grid-cols-1 gap-1">
            <Link
              to="/"
              onClick={() => setMobileMenuOpen(false)}
              className="px-3 py-2.5 rounded-xl text-sm font-semibold text-navy-900 dark:text-white hover:bg-slate-100 dark:hover:bg-navy-800 flex items-center gap-2.5"
            >
              <ShieldCheck className="w-4 h-4 text-teal" />
              {t('nav.home')}
            </Link>
            <Link
              to="/services"
              onClick={() => setMobileMenuOpen(false)}
              className="px-3 py-2.5 rounded-xl text-sm font-semibold text-navy-900 dark:text-white hover:bg-slate-100 dark:hover:bg-navy-800 flex items-center gap-2.5"
            >
              <Layers className="w-4 h-4 text-teal" />
              {t('nav.services')}
            </Link>
            <Link
              to="/documents"
              onClick={() => setMobileMenuOpen(false)}
              className="px-3 py-2.5 rounded-xl text-sm font-semibold text-navy-900 dark:text-white hover:bg-slate-100 dark:hover:bg-navy-800 flex items-center gap-2.5"
            >
              <FileCheck2 className="w-4 h-4 text-teal" />
              {t('nav.documents')}
            </Link>
            <Link
              to="/centers"
              onClick={() => setMobileMenuOpen(false)}
              className="px-3 py-2.5 rounded-xl text-sm font-semibold text-navy-900 dark:text-white hover:bg-slate-100 dark:hover:bg-navy-800 flex items-center gap-2.5"
            >
              <MapPin className="w-4 h-4 text-teal" />
              {t('nav.centers')}
            </Link>
            <Link
              to="/chatbot"
              onClick={() => setMobileMenuOpen(false)}
              className="px-3 py-2.5 rounded-xl text-sm font-semibold text-teal-700 dark:text-teal-300 bg-teal-50 dark:bg-teal-900/30 flex items-center gap-2.5"
            >
              <Sparkles className="w-4 h-4 text-teal" />
              {t('nav.assistant')}
            </Link>
          </div>

          <div className="pt-3 border-t border-slate-200 dark:border-navy-700 flex items-center justify-between">
            <button
              onClick={toggleTheme}
              className="flex items-center gap-2 px-3 py-2 text-xs font-semibold text-slate-700 dark:text-slate-300 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-gold" /> : <Moon className="w-4 h-4 text-slate-500" />}
              <span>{theme === 'dark' ? 'Light Mode' : 'Dark Mode'}</span>
            </button>
          </div>

          <div className="pt-2 flex flex-col gap-2">
            {isAuthenticated && user ? (
              <>
                {user.role === 'admin' && (
                  <Link
                    to="/admin"
                    onClick={() => setMobileMenuOpen(false)}
                    className="w-full py-2.5 text-center text-xs font-bold bg-gold/15 text-gold-700 dark:text-gold-300 rounded-xl border border-gold/40"
                  >
                    Admin Dashboard
                  </Link>
                )}
                <Link
                  to="/profile"
                  onClick={() => setMobileMenuOpen(false)}
                  className="w-full py-2.5 text-center text-xs font-bold text-navy-900 dark:text-white bg-slate-100 dark:bg-navy-800 rounded-xl"
                >
                  {t('nav.profile')} ({user.name.split(' ')[0]})
                </Link>
                <button
                  onClick={handleLogout}
                  className="w-full py-2.5 text-center text-xs font-bold text-rose-600 bg-rose-50 dark:bg-rose-950/40 rounded-xl"
                >
                  {t('nav.logout')}
                </button>
              </>
            ) : (
              <div className="grid grid-cols-2 gap-2">
                <Link
                  to="/login"
                  onClick={() => setMobileMenuOpen(false)}
                  className="py-2.5 text-center text-xs font-bold text-navy-900 dark:text-white border border-slate-200 dark:border-navy-700 rounded-xl"
                >
                  {t('nav.login')}
                </Link>
                <Link
                  to="/register"
                  onClick={() => setMobileMenuOpen(false)}
                  className="py-2.5 text-center text-xs font-bold text-white bg-teal rounded-xl shadow-sm"
                >
                  {t('nav.register')}
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
};

export default Navbar;

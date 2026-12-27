import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Search,
  ArrowRight,
  CreditCard,
  Fingerprint,
  Vote,
  Globe,
  Baby,
  FileSpreadsheet,
  CheckCircle,
  Sparkles
} from 'lucide-react';

export const HeroSearch: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [searchTerm, setSearchTerm] = useState('');

  const quickServices = [
    { id: 'pan-card', label: 'PAN Card', icon: CreditCard, color: 'text-blue-500 bg-blue-50 dark:bg-blue-950/40' },
    { id: 'aadhaar-update', label: 'Aadhaar Enrolment', icon: Fingerprint, color: 'text-teal bg-teal-50 dark:bg-teal-950/40' },
    { id: 'voter-id', label: 'Voter ID (EPIC)', icon: Vote, color: 'text-amber-500 bg-amber-50 dark:bg-amber-950/40' },
    { id: 'passport', label: 'Indian Passport', icon: Globe, color: 'text-indigo-500 bg-indigo-50 dark:bg-indigo-950/40' },
    { id: 'birth-certificate', label: 'Birth Certificate', icon: Baby, color: 'text-emerald-500 bg-emerald-50 dark:bg-emerald-950/40' },
    { id: 'income-certificate', label: 'Income Certificate', icon: FileSpreadsheet, color: 'text-rose-500 bg-rose-50 dark:bg-rose-950/40' },
  ];

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchTerm.trim()) {
      navigate(`/services?q=${encodeURIComponent(searchTerm.trim())}`);
    } else {
      navigate('/services');
    }
  };

  return (
    <div className="relative overflow-hidden pt-12 pb-16 lg:pt-20 lg:pb-24">
      {/* Background Decorative Glows */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-gradient-to-tr from-teal/15 via-gold/10 to-transparent blur-3xl rounded-full pointer-events-none -z-10" />

      <div className="max-w-5xl mx-auto px-4 text-center">
        {/* Civic Badge */}
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-teal-50 dark:bg-teal-950/60 border border-teal-200/80 dark:border-teal-800/80 text-teal-800 dark:text-teal-300 text-xs font-bold mb-6 shadow-sm animate-pulse-subtle">
          <Sparkles className="w-3.5 h-3.5 text-teal" />
          <span>{t('hero.badge')}</span>
          <span className="w-1.5 h-1.5 rounded-full bg-teal" />
          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Ver 2.4</span>
        </div>

        {/* Headline */}
        <h1 className="text-3xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-navy-900 dark:text-white leading-[1.15] mb-6">
          {t('hero.title')}{' '}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-teal via-teal-600 to-navy-700 dark:from-teal-300 dark:to-teal-500">
            Made Effortless
          </span>
        </h1>

        {/* Subtitle */}
        <p className="max-w-2xl mx-auto text-base sm:text-lg text-slate-600 dark:text-slate-300 mb-10 leading-relaxed font-normal">
          {t('hero.subtitle')}
        </p>

        {/* Hero Search Box */}
        <form
          onSubmit={handleSearchSubmit}
          className="relative max-w-3xl mx-auto mb-10 group"
        >
          <div className="relative flex items-center bg-white dark:bg-navy-900 rounded-2xl shadow-civic-lg border-2 border-slate-200 dark:border-navy-700 focus-within:border-teal dark:focus-within:border-teal transition-all p-2">
            <div className="pl-4 pr-2 text-slate-400">
              <Search className="w-6 h-6 text-teal" />
            </div>
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder={t('hero.searchPlaceholder')}
              className="w-full py-3.5 px-2 bg-transparent text-navy-900 dark:text-white placeholder:text-slate-400 text-sm sm:text-base outline-none font-medium"
            />
            <button
              type="submit"
              className="hidden sm:inline-flex items-center gap-2 px-6 py-3.5 bg-gradient-to-r from-teal to-teal-600 hover:from-teal-600 hover:to-teal-700 text-white font-bold text-sm rounded-xl shadow-md transition-all active:scale-95 shrink-0"
            >
              <span>{t('hero.searchButton')}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
          <button
            type="submit"
            className="sm:hidden w-full mt-3 flex items-center justify-center gap-2 py-3 bg-teal text-white font-bold text-sm rounded-xl shadow-md"
          >
            <span>{t('hero.searchButton')}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {/* Quick Service Cards */}
        <div className="space-y-3">
          <div className="flex items-center justify-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-400">
            <span>{t('hero.quickServices')}</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {quickServices.map((service) => {
              const Icon = service.icon;
              return (
                <button
                  key={service.id}
                  onClick={() => navigate(`/services/${service.id}`)}
                  className="flex flex-col items-center p-3.5 rounded-xl bg-white/80 dark:bg-navy-900/80 border border-slate-200/90 dark:border-navy-700/80 hover:border-teal hover:shadow-civic transition-all duration-200 group text-center"
                >
                  <div
                    className={`w-10 h-10 rounded-lg flex items-center justify-center mb-2 group-hover:scale-110 transition-transform ${service.color}`}
                  >
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-xs font-bold text-navy-900 dark:text-slate-200 group-hover:text-teal transition-colors">
                    {service.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Trust Note */}
        <div className="mt-8 flex items-center justify-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <CheckCircle className="w-4 h-4 text-emerald-500" />
          <span>{t('hero.verifiedNotice')}</span>
        </div>
      </div>
    </div>
  );
};

export default HeroSearch;

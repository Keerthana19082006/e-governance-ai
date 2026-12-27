import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  ShieldCheck,
  Search,
  FileCheck2,
  ExternalLink,
  MapPin,
  Bot,
  ArrowRight,
  Sparkles,
  Users,
  CheckCircle2,
  Building2,
  Award
} from 'lucide-react';
import HeroSearch from '../../components/HeroSearch';
import ServiceCard from '../../components/ServiceCard';
import LoadingSpinner from '../../components/LoadingSpinner';
import servicesService from '../../services/servicesService';
import { GovernmentService } from '../../types';

export const HomePage: React.FC = () => {
  const { t } = useTranslation();
  const [popularServices, setPopularServices] = useState<GovernmentService[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchPopular = async () => {
      try {
        const services = await servicesService.getPopularServices();
        setPopularServices(services.slice(0, 6));
      } finally {
        setIsLoading(false);
      }
    };
    fetchPopular();
  }, []);

  const stats = [
    { value: t('stats.servicesCount'), label: t('stats.servicesLabel'), icon: Building2 },
    { value: t('stats.citizensCount'), label: t('stats.citizensLabel'), icon: Users },
    { value: t('stats.centersCount'), label: t('stats.centersLabel'), icon: MapPin },
    { value: t('stats.accuracy'), label: t('stats.accuracyLabel'), icon: Award },
  ];

  const steps = [
    {
      num: '01',
      title: t('howItWorks.step1Title'),
      desc: t('howItWorks.step1Desc'),
      icon: Search,
    },
    {
      num: '02',
      title: t('howItWorks.step2Title'),
      desc: t('howItWorks.step2Desc'),
      icon: FileCheck2,
    },
    {
      num: '03',
      title: t('howItWorks.step3Title'),
      desc: t('howItWorks.step3Desc'),
      icon: ExternalLink,
    },
    {
      num: '04',
      title: t('howItWorks.step4Title'),
      desc: t('howItWorks.step4Desc'),
      icon: MapPin,
    },
  ];

  return (
    <div className="space-y-16 sm:space-y-24 pb-16">
      {/* 1. Hero Section */}
      <HeroSearch />

      {/* 2. Key Statistics Bar */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
          {stats.map((stat, idx) => {
            const Icon = stat.icon;
            return (
              <div
                key={idx}
                className="p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700/80 shadow-civic flex items-center gap-4 hover:-translate-y-0.5 transition-transform"
              >
                <div className="w-12 h-12 rounded-xl bg-teal-50 dark:bg-teal-950/60 border border-teal-200 dark:border-teal-800 text-teal flex items-center justify-center shrink-0">
                  <Icon className="w-6 h-6" />
                </div>
                <div>
                  <div className="text-2xl sm:text-3xl font-black text-navy-900 dark:text-white tracking-tight">
                    {stat.value}
                  </div>
                  <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                    {stat.label}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* 3. Popular Services Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-teal mb-1">
              <Sparkles className="w-4 h-4 text-gold" />
              <span>Essential Citizen Assistance</span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-navy-900 dark:text-white tracking-tight">
              Most Requested Public Services
            </h2>
          </div>
          <Link
            to="/services"
            className="inline-flex items-center gap-2 text-sm font-bold text-teal hover:text-teal-600 dark:text-teal-300 dark:hover:text-teal-200 transition-colors"
          >
            <span>Explore All 40+ Services</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        {isLoading ? (
          <LoadingSpinner message="Loading popular services..." />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {popularServices.map((service) => (
              <ServiceCard key={service.id} service={service} />
            ))}
          </div>
        )}
      </section>

      {/* 4. How It Works Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="p-8 sm:p-12 rounded-3xl bg-gradient-to-br from-navy-900 via-navy-800 to-navy-950 text-white shadow-civic-lg border border-navy-700/80">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-bold uppercase tracking-wider text-gold">
              Simple & Transparent
            </span>
            <h2 className="text-2xl sm:text-4xl font-extrabold tracking-tight mt-1 mb-3">
              {t('howItWorks.title')}
            </h2>
            <p className="text-sm text-slate-300">
              {t('howItWorks.subtitle')}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {steps.map((step, idx) => {
              const Icon = step.icon;
              return (
                <div
                  key={idx}
                  className="p-6 rounded-2xl bg-navy-800/60 border border-navy-700/80 hover:border-teal/50 transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <span className="text-xs font-mono font-black text-teal">
                        {step.num}
                      </span>
                      <div className="w-9 h-9 rounded-xl bg-teal/20 text-teal-300 flex items-center justify-center">
                        <Icon className="w-4 h-4" />
                      </div>
                    </div>
                    <h3 className="text-base font-bold text-white mb-2">
                      {step.title}
                    </h3>
                    <p className="text-xs text-slate-400 leading-relaxed">
                      {step.desc}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 5. Multilingual AI Assistant CTA Card */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="p-8 sm:p-10 rounded-3xl bg-gradient-to-r from-teal via-teal-600 to-teal-700 text-white shadow-teal-glow flex flex-col lg:flex-row items-center justify-between gap-8">
          <div className="space-y-3 max-w-xl">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 text-xs font-bold uppercase tracking-wider">
              <Bot className="w-4 h-4" />
              <span>Multilingual Civic AI</span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              Have questions about eligibility or complex forms?
            </h2>
            <p className="text-sm text-teal-50 leading-relaxed">
              Ask our dedicated Civic AI Assistant in English, தமிழ் (Tamil), తెలుగు (Telugu), or हिन्दी (Hindi). Receive instant, verified answers and direct portal links.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-3 shrink-0">
            <Link
              to="/chatbot"
              className="px-6 py-3.5 bg-navy-900 hover:bg-navy-950 text-white font-bold text-sm rounded-xl shadow-lg transition-all active:scale-95 flex items-center gap-2"
            >
              <span>Launch AI Assistant</span>
              <Bot className="w-4 h-4 text-teal" />
            </Link>
            <Link
              to="/documents"
              className="px-6 py-3.5 bg-white/10 hover:bg-white/20 text-white font-bold text-sm rounded-xl border border-white/30 transition-all"
            >
              <span>Prepare Checklist</span>
            </Link>
          </div>
        </div>
      </section>

      {/* 6. Trust & Transparency Guarantees */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="p-8 rounded-3xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic">
          <div className="text-center max-w-xl mx-auto mb-8">
            <h3 className="text-lg font-bold text-navy-900 dark:text-white">
              Why Citizens Trust e-Governance Assistance
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Built on the principles of open civic technology and verified public data.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 text-center sm:text-left">
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-navy-800/50 border border-slate-100 dark:border-navy-700">
              <CheckCircle2 className="w-6 h-6 text-emerald-500 mb-2 sm:mx-0 mx-auto" />
              <h4 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
                Zero Intermediary
              </h4>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Direct connections to official government domains (.gov.in, .nic.in). No hidden convenience charges.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-50 dark:bg-navy-800/50 border border-slate-100 dark:border-navy-700">
              <ShieldCheck className="w-6 h-6 text-teal mb-2 sm:mx-0 mx-auto" />
              <h4 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
                Local-First Privacy
              </h4>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Your personal document checklists and notes remain securely inside your local browser.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-50 dark:bg-navy-800/50 border border-slate-100 dark:border-navy-700">
              <MapPin className="w-6 h-6 text-gold mb-2 sm:mx-0 mx-auto" />
              <h4 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
                Verified Centers
              </h4>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                All physical centers are cross-checked with active state administrative registries.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default HomePage;

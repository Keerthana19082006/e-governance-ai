import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  ExternalLink,
  Clock,
  Coins,
  ShieldCheck,
  CheckCircle2,
  FileCheck2,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  MapPin,
  ArrowRight,
  Bookmark,
  Share2
} from 'lucide-react';
import { getApiErrorMessage } from '../api/client';
import { GovernmentService } from '../types';
import { useAuth } from '../context/useAuth';
import { useToast } from '../context/ToastContext';

interface ServiceDetailsProps {
  service: GovernmentService;
}

export const ServiceDetails: React.FC<ServiceDetailsProps> = ({ service }) => {
  const { t } = useTranslation();
  const { isServiceSaved, toggleSaveService, isAuthenticated, isLoading: isAuthLoading } = useAuth();
  const { success, info, error: showError } = useToast();
  const [openFaqIndex, setOpenFaqIndex] = useState<number | null>(0);

  const isSaved = isServiceSaved(service.id);

  const handleShare = () => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(window.location.href);
      success('Service link copied to clipboard!');
    }
  };

  const handleBookmark = async () => {
    if (isAuthLoading) return;
    if (!isAuthenticated) {
      info('Please sign in to save this service to your profile');
      return;
    }
    try {
      const nowSaved = await toggleSaveService(service.id);
      if (nowSaved) {
        success(`Saved "${service.title}"!`);
      } else {
        info(`Removed "${service.title}" from saved services.`);
      }
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to update saved services.'));
    }
  };

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <div className="p-6 sm:p-8 rounded-3xl bg-gradient-to-br from-navy-900 via-navy-800 to-navy-950 text-white shadow-civic-lg border border-navy-700/80">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div className="flex items-center gap-2">
            <span className="px-3 py-1 rounded-lg bg-teal/20 text-teal-300 border border-teal/40 text-xs font-bold uppercase tracking-wider">
              {service.category}
            </span>
            <span className="text-xs text-slate-400 font-mono">
              Code: {service.code}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleBookmark}
              className={`p-2.5 rounded-xl border transition-all ${
                isSaved
                  ? 'bg-gold text-navy-900 border-gold'
                  : 'bg-navy-800/80 border-navy-700 text-slate-300 hover:text-white'
              }`}
              title={isSaved ? 'Bookmarked' : 'Bookmark service'}
            >
              <Bookmark className={`w-4 h-4 ${isSaved ? 'fill-current' : ''}`} />
            </button>
            <button
              onClick={handleShare}
              className="p-2.5 rounded-xl bg-navy-800/80 border border-navy-700 text-slate-300 hover:text-white transition-all"
              title="Share service"
            >
              <Share2 className="w-4 h-4" />
            </button>
          </div>
        </div>

        <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight mb-4">
          {service.title}
        </h1>
        <p className="text-sm sm:text-base text-slate-300 leading-relaxed max-w-3xl mb-8">
          {service.fullDescription}
        </p>

        {/* Quick Facts Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-6 border-t border-navy-700/60">
          <div className="flex items-center gap-3 p-3.5 rounded-2xl bg-navy-800/50 border border-navy-700">
            <div className="w-10 h-10 rounded-xl bg-teal/20 text-teal-300 flex items-center justify-center shrink-0">
              <Clock className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[10px] uppercase font-bold text-slate-400">
                {t('services.processingTime')}
              </div>
              <div className="text-xs font-semibold text-white">
                {service.processingTime}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 p-3.5 rounded-2xl bg-navy-800/50 border border-navy-700">
            <div className="w-10 h-10 rounded-xl bg-gold/20 text-gold flex items-center justify-center shrink-0">
              <Coins className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[10px] uppercase font-bold text-slate-400">
                {t('services.statutoryFee')}
              </div>
              <div className="text-xs font-semibold text-white">
                {service.fee}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 p-3.5 rounded-2xl bg-navy-800/50 border border-navy-700">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center shrink-0">
              <FileCheck2 className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[10px] uppercase font-bold text-slate-400">
                Required Proofs
              </div>
              <div className="text-xs font-semibold text-white">
                {service.requiredDocumentsCount} Key Documents
              </div>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="mt-8 flex flex-wrap items-center gap-4">
          <a
            href={service.officialPortalUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 px-6 py-3.5 bg-teal hover:bg-teal-600 text-white font-bold text-sm rounded-xl shadow-teal-glow transition-all active:scale-95"
          >
            <span>Apply on {service.officialPortalName}</span>
            <ExternalLink className="w-4 h-4" />
          </a>

          <Link
            to={`/documents?service=${service.id}`}
            className="inline-flex items-center gap-2 px-6 py-3.5 bg-white/10 hover:bg-white/20 text-white font-bold text-sm rounded-xl border border-white/20 transition-all"
          >
            <span>Open Document Checklist</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Main Grid: Eligibility & Documents */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Eligibility Criteria */}
        <div className="p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic">
          <h2 className="text-base font-bold text-navy-900 dark:text-white mb-4 flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-teal" />
            <span>Eligibility Criteria</span>
          </h2>
          <ul className="space-y-3">
            {service.eligibility.map((item, idx) => (
              <li key={idx} className="flex items-start gap-3 text-xs sm:text-sm text-slate-700 dark:text-slate-300">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                <span className="leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Required Documents */}
        <div className="p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-navy-900 dark:text-white flex items-center gap-2">
              <FileCheck2 className="w-5 h-5 text-teal" />
              <span>Required Documents</span>
            </h2>
            <Link
              to={`/documents?service=${service.id}`}
              className="text-xs font-bold text-teal hover:underline"
            >
              Interactive Checklist →
            </Link>
          </div>
          <ul className="space-y-3">
            {service.requiredDocuments.map((doc, idx) => (
              <li key={idx} className="flex items-start gap-3 text-xs sm:text-sm text-slate-700 dark:text-slate-300">
                <div className="w-5 h-5 rounded-md bg-teal-50 dark:bg-teal-950/60 border border-teal-200 text-teal flex items-center justify-center font-bold text-[10px] shrink-0 mt-0.5">
                  {idx + 1}
                </div>
                <span className="leading-relaxed">{doc}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Step-by-Step Progress Application Guide */}
      <div className="p-6 sm:p-8 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic">
        <h2 className="text-lg font-bold text-navy-900 dark:text-white mb-6">
          {t('services.stepsGuide')}
        </h2>

        <div className="relative pl-6 sm:pl-8 border-l-2 border-teal space-y-8">
          {service.steps.map((step) => (
            <div key={step.stepNumber} className="relative group">
              <div className="absolute -left-[31px] sm:-left-[39px] top-0 w-8 h-8 rounded-full bg-navy-900 dark:bg-teal text-white flex items-center justify-center font-bold text-xs shadow-md">
                {step.stepNumber}
              </div>
              <h3 className="text-sm sm:text-base font-bold text-navy-900 dark:text-white mb-1.5">
                {step.title}
              </h3>
              <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                {step.description}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Nearby Centers Teaser */}
      <div className="p-6 rounded-2xl bg-gradient-to-r from-teal-50 to-mint dark:from-navy-900 dark:to-navy-800 border border-teal/20 shadow-civic flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-teal text-white flex items-center justify-center shrink-0 shadow-md">
            <MapPin className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-base font-bold text-navy-900 dark:text-white">
              Need in-person assistance for this service?
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              Find nearest authorized CSCs, Aadhaar Seva Kendras, and Taluk offices on our interactive map.
            </p>
          </div>
        </div>
        <Link
          to="/centers"
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-navy-900 hover:bg-navy-800 dark:bg-teal dark:hover:bg-teal-600 text-white rounded-xl text-xs font-bold transition-all shrink-0 shadow-sm"
        >
          <span>Locate Centers</span>
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {/* FAQs Section */}
      {service.faqs && service.faqs.length > 0 && (
        <div className="p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic">
          <h2 className="text-lg font-bold text-navy-900 dark:text-white mb-4">
            {t('services.faqsTitle')}
          </h2>
          <div className="space-y-3">
            {service.faqs.map((faq, idx) => {
              const isOpen = openFaqIndex === idx;
              return (
                <div
                  key={idx}
                  className="rounded-xl border border-slate-200 dark:border-navy-700/80 overflow-hidden"
                >
                  <button
                    onClick={() => setOpenFaqIndex(isOpen ? null : idx)}
                    className="w-full flex items-center justify-between p-4 text-left font-bold text-xs sm:text-sm text-navy-900 dark:text-white hover:bg-slate-50 dark:hover:bg-navy-800/50 transition-colors"
                  >
                    <span>{faq.question}</span>
                    {isOpen ? (
                      <ChevronUp className="w-4 h-4 text-teal shrink-0" />
                    ) : (
                      <ChevronDown className="w-4 h-4 text-slate-400 shrink-0" />
                    )}
                  </button>
                  {isOpen && (
                    <div className="p-4 pt-0 text-xs text-slate-600 dark:text-slate-300 border-t border-slate-100 dark:border-navy-800 bg-slate-50/50 dark:bg-navy-950/30 leading-relaxed">
                      {faq.answer}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div className="p-4 rounded-xl bg-slate-100 dark:bg-navy-950/60 border border-slate-200 dark:border-navy-800 text-slate-500 dark:text-slate-400 text-xs flex items-start gap-2.5">
        <AlertCircle className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <span className="leading-relaxed">{t('services.disclaimer')}</span>
      </div>
    </div>
  );
};

export default ServiceDetails;

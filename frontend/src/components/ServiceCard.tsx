import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  CreditCard,
  Fingerprint,
  Vote,
  Globe,
  Baby,
  FileSpreadsheet,
  Car,
  Wheat,
  HeartPulse,
  ArrowRight,
  Bookmark,
  FileCheck2,
  Clock,
  ShieldCheck,
  CheckCircle2,
  LucideIcon
} from 'lucide-react';
import { getApiErrorMessage } from '../api/client';
import { GovernmentService } from '../types';
import { useAuth } from '../context/useAuth';
import { useToast } from '../context/ToastContext';

const ICON_MAP: Record<string, LucideIcon> = {
  CreditCard,
  Fingerprint,
  Vote,
  Globe,
  Baby,
  FileSpreadsheet,
  Car,
  Wheat,
  HeartPulse,
};

interface ServiceCardProps {
  service: GovernmentService;
}

export const ServiceCard: React.FC<ServiceCardProps> = ({ service }) => {
  const { t } = useTranslation();
  const { isServiceSaved, toggleSaveService, isAuthenticated, isLoading: isAuthLoading } = useAuth();
  const { success, info, error: showError } = useToast();

  const IconComponent = ICON_MAP[service.iconName] || ShieldCheck;
  const isSaved = isServiceSaved(service.id);

  const handleBookmark = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (isAuthLoading) return;
    if (!isAuthenticated) {
      info('Please sign in to save services to your profile');
      return;
    }
    try {
      const nowSaved = await toggleSaveService(service.id);
      if (nowSaved) {
        success(`Saved "${service.title}" to your citizen profile!`);
      } else {
        info(`Removed "${service.title}" from saved services.`);
      }
    } catch (err) {
      showError(getApiErrorMessage(err, 'Could not update saved services.'));
    }
  };

  const categoryColors: Record<string, string> = {
    identity: 'bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300 border-teal-200 dark:border-teal-800',
    certificates: 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border-amber-200 dark:border-amber-800',
    welfare: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800',
    transport: 'bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 border-blue-200 dark:border-blue-800',
    business: 'bg-purple-50 text-purple-700 dark:bg-purple-950/60 dark:text-purple-300 border-purple-200 dark:border-purple-800',
    education: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800',
  };

  return (
    <div className="group relative flex flex-col justify-between rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700/80 p-6 shadow-civic hover:shadow-civic-lg hover:border-teal/50 transition-all duration-300 hover:-translate-y-1">
      {/* Top Bar: Icon + Category Badge + Bookmark */}
      <div>
        <div className="flex items-start justify-between gap-3 mb-4">
          <div className="w-12 h-12 rounded-xl bg-mint-100 dark:bg-navy-800 border border-teal/20 text-teal flex items-center justify-center group-hover:scale-105 group-hover:bg-teal group-hover:text-white transition-all duration-300">
            <IconComponent className="w-6 h-6" />
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`px-2.5 py-1 text-[11px] font-bold rounded-lg uppercase tracking-wider border ${
                categoryColors[service.category] || categoryColors.identity
              }`}
            >
              {service.category}
            </span>
            <button
              onClick={handleBookmark}
              className={`p-2 rounded-xl transition-all ${
                isSaved
                  ? 'text-gold fill-gold bg-gold/10'
                  : 'text-slate-400 hover:text-gold hover:bg-slate-100 dark:hover:bg-navy-800'
              }`}
              title={isSaved ? 'Remove bookmark' : 'Bookmark service'}
              aria-label="Bookmark service"
            >
              <Bookmark className={`w-4 h-4 ${isSaved ? 'fill-gold' : ''}`} />
            </button>
          </div>
        </div>

        {/* Title & Short Description */}
        <h3 className="text-base font-bold text-navy-900 dark:text-white group-hover:text-teal transition-colors mb-2 line-clamp-1">
          {service.title}
        </h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 leading-relaxed mb-4">
          {service.shortDescription}
        </p>

        {/* Eligibility Snapshot */}
        <div className="mb-4 p-3 rounded-xl bg-slate-50 dark:bg-navy-950/60 border border-slate-100 dark:border-navy-800/80">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1.5 flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3 text-teal" />
            <span>Eligibility Summary</span>
          </div>
          <p className="text-xs text-slate-700 dark:text-slate-300 line-clamp-2">
            {service.eligibility[0] || 'All Indian Citizens'}
          </p>
        </div>
      </div>

      {/* Meta Indicators & CTA Button */}
      <div className="pt-4 border-t border-slate-100 dark:border-navy-800 space-y-3">
        <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <div className="flex items-center gap-1.5">
            <FileCheck2 className="w-3.5 h-3.5 text-teal" />
            <span>
              <strong className="text-navy-900 dark:text-slate-200 font-semibold">
                {service.requiredDocumentsCount}
              </strong>{' '}
              {t('services.documentsCount')}
            </span>
          </div>
          <div className="flex items-center gap-1 text-[11px] text-slate-400">
            <Clock className="w-3 h-3" />
            <span className="truncate max-w-[110px]">{service.processingTime.split('(')[0]}</span>
          </div>
        </div>

        <Link
          to={`/services/${service.id}`}
          className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl text-xs font-bold text-teal dark:text-teal-300 bg-teal-50 dark:bg-teal-950/40 hover:bg-teal hover:text-white dark:hover:bg-teal dark:hover:text-white transition-all duration-200 group/btn"
        >
          <span>{t('services.viewDetails')}</span>
          <ArrowRight className="w-3.5 h-3.5 group-hover/btn:translate-x-1 transition-transform" />
        </Link>
      </div>
    </div>
  );
};

export default ServiceCard;

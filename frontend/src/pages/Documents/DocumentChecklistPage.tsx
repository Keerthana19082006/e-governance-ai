import React from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { FileCheck2, ShieldCheck, CheckCircle } from 'lucide-react';
import DocumentChecklist from '../../components/DocumentChecklist';

export const DocumentChecklistPage: React.FC = () => {
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
  const initialServiceId = searchParams.get('service') || 'pan-card';

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 lg:py-16 space-y-8">
      {/* Header */}
      <div className="text-center max-w-2xl mx-auto space-y-3">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-teal-50 dark:bg-teal-950/60 border border-teal-200 text-teal-800 dark:text-teal-300 text-xs font-bold">
          <FileCheck2 className="w-3.5 h-3.5 text-teal" />
          <span>Verified Preparation Tool</span>
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-navy-900 dark:text-white tracking-tight">
          {t('documents.title')}
        </h1>
        <p className="text-sm sm:text-base text-slate-600 dark:text-slate-300">
          {t('documents.subtitle')}
        </p>
      </div>

      {/* Main Checklist Component */}
      <DocumentChecklist initialServiceId={initialServiceId} />

      {/* Preparation Best Practices & Guidelines */}
      <div className="p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic space-y-4 no-print">
        <h3 className="text-base font-bold text-navy-900 dark:text-white flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-teal" />
          <span>Official Document Verification Best Practices</span>
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs text-slate-600 dark:text-slate-300">
          <div className="flex items-start gap-2.5">
            <CheckCircle className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>
              <strong>Matching Names:</strong> Ensure spelling of your full name, father’s name, and DOB match identically across all supporting proof documents.
            </span>
          </div>
          <div className="flex items-start gap-2.5">
            <CheckCircle className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>
              <strong>Recent Utility Bills:</strong> Address proofs like electricity or water bills must typically be issued within the last 90 days.
            </span>
          </div>
          <div className="flex items-start gap-2.5">
            <CheckCircle className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>
              <strong>DigiLocker Integration:</strong> Many portals accept DigiLocker electronic certificates directly without requiring physical scanning.
            </span>
          </div>
          <div className="flex items-start gap-2.5">
            <CheckCircle className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>
              <strong>Self-Attestation:</strong> When photocopies are requested at counter visits, sign across the bottom with the date in blue/black ink.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DocumentChecklistPage;

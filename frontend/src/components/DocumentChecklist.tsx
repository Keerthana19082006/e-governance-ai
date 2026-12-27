import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import confetti from 'canvas-confetti';
import {
  CheckSquare,
  Square,
  Printer,
  FileCheck2,
  ShieldCheck,
  Search,
  Upload,
  AlertCircle,
  Sparkles,
  Info,
  ChevronDown
} from 'lucide-react';
import { MOCK_SERVICES, MOCK_DOCUMENTS } from '../api/mockData';
import { DocumentItem } from '../types';

interface DocumentChecklistProps {
  initialServiceId?: string;
}

export const DocumentChecklist: React.FC<DocumentChecklistProps> = ({
  initialServiceId = 'pan-card',
}) => {
  const { t } = useTranslation();
  const [selectedServiceId, setSelectedServiceId] = useState(initialServiceId);
  const [checkedDocIds, setCheckedDocIds] = useState<Record<string, boolean>>({});
  const [docSearch, setDocSearch] = useState('');
  const [uploadedFiles, setUploadedFiles] = useState<Record<string, string>>({});

  const currentService = MOCK_SERVICES.find((s) => s.id === selectedServiceId) || MOCK_SERVICES[0];

  // Retrieve relevant documents based on service title
  const serviceDocs: DocumentItem[] = MOCK_DOCUMENTS.filter((doc) =>
    doc.services.some(
      (s) =>
        currentService.title.toLowerCase().includes(s.toLowerCase()) ||
        s.toLowerCase().includes(currentService.title.toLowerCase())
    )
  );

  // If no direct matches, fallback to standard identity documents
  const displayDocs = serviceDocs.length > 0 ? serviceDocs : MOCK_DOCUMENTS.slice(0, 4);

  const filteredDocs = displayDocs.filter(
    (doc) =>
      doc.name.toLowerCase().includes(docSearch.toLowerCase()) ||
      doc.description.toLowerCase().includes(docSearch.toLowerCase()) ||
      doc.acceptableProofs.some((p) => p.toLowerCase().includes(docSearch.toLowerCase()))
  );

  // Reset or load checked state when service changes
  useEffect(() => {
    try {
      const savedChecks = localStorage.getItem(`egov_checklist_${selectedServiceId}`);
      if (savedChecks) {
        setCheckedDocIds(JSON.parse(savedChecks));
      } else {
        setCheckedDocIds({});
      }
    } catch {
      setCheckedDocIds({});
    }
  }, [selectedServiceId]);

  const toggleCheck = (id: string) => {
    const updated = { ...checkedDocIds, [id]: !checkedDocIds[id] };
    setCheckedDocIds(updated);
    localStorage.setItem(`egov_checklist_${selectedServiceId}`, JSON.stringify(updated));

    // Check if all are now checked
    const totalCount = displayDocs.length;
    const checkedCount = displayDocs.filter((d) => updated[d.id]).length;
    if (checkedCount === totalCount && totalCount > 0) {
      confetti({
        particleCount: 80,
        spread: 70,
        origin: { y: 0.6 },
        colors: ['#00A6A6', '#F4B942', '#102A43', '#10B981'],
      });
    }
  };

  const handleFileUpload = (docId: string, e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadedFiles((prev) => ({
        ...prev,
        [docId]: file.name,
      }));
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const completedCount = displayDocs.filter((d) => checkedDocIds[d.id]).length;
  const progressPercent = displayDocs.length > 0 ? Math.round((completedCount / displayDocs.length) * 100) : 0;

  return (
    <div className="space-y-6">
      {/* Service Selector & Print Action */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 p-5 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic no-print">
        <div className="flex-1">
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-1.5">
            {t('documents.selectService')}
          </label>
          <div className="relative">
            <select
              value={selectedServiceId}
              onChange={(e) => setSelectedServiceId(e.target.value)}
              className="w-full appearance-none py-2.5 pl-4 pr-10 rounded-xl bg-slate-50 dark:bg-navy-800 border border-slate-200 dark:border-navy-700 font-bold text-sm text-navy-900 dark:text-white outline-none focus:ring-2 focus:ring-teal"
            >
              {MOCK_SERVICES.map((srv) => (
                <option key={srv.id} value={srv.id}>
                  {srv.title}
                </option>
              ))}
            </select>
            <ChevronDown className="w-4 h-4 text-slate-400 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
        </div>

        <button
          onClick={handlePrint}
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-navy-900 hover:bg-navy-800 dark:bg-teal dark:hover:bg-teal-600 text-white rounded-xl text-xs font-bold transition-all shadow-sm active:scale-95"
        >
          <Printer className="w-4 h-4" />
          <span>{t('documents.print')}</span>
        </button>
      </div>

      {/* Progress Card */}
      <div className="p-6 rounded-2xl bg-gradient-to-br from-mint-50 via-white to-white dark:from-navy-900 dark:via-navy-900 dark:to-navy-800 border border-teal/20 shadow-civic print-area">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-bold text-teal uppercase tracking-wider mb-1">
              <Sparkles className="w-4 h-4 text-gold" />
              <span>{t('documents.progress')}</span>
            </div>
            <h3 className="text-lg font-extrabold text-navy-900 dark:text-white">
              {currentService.title} Checklist
            </h3>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-2xl font-black text-navy-900 dark:text-white">
              {progressPercent}%
            </span>
            <div className="text-right text-xs text-slate-500 dark:text-slate-400">
              <strong className="text-teal font-bold">{completedCount}</strong> of{' '}
              {displayDocs.length} Ready
            </div>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="w-full h-3 bg-slate-200 dark:bg-navy-800 rounded-full overflow-hidden p-0.5">
          <div
            className="h-full bg-gradient-to-r from-teal to-emerald-400 rounded-full transition-all duration-500"
            style={{ width: `${progressPercent}%` }}
          />
        </div>

        {progressPercent === 100 && (
          <div className="mt-4 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-300 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200 text-xs font-semibold flex items-center gap-2 animate-in fade-in">
            <CheckSquare className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>
              Outstanding! You have prepared all required documents for {currentService.title}.
            </span>
          </div>
        )}
      </div>

      {/* Filter and Local Notice */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 no-print">
        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={docSearch}
            onChange={(e) => setDocSearch(e.target.value)}
            placeholder={t('documents.searchDoc')}
            className="w-full pl-9 pr-4 py-2 rounded-xl text-xs bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 outline-none focus:border-teal"
          />
        </div>

        <div className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
          <ShieldCheck className="w-4 h-4 text-teal shrink-0" />
          <span className="text-[11px]">{t('documents.localNotice')}</span>
        </div>
      </div>

      {/* Checklist Items */}
      <div className="space-y-3 print-area">
        {filteredDocs.map((doc) => {
          const isChecked = !!checkedDocIds[doc.id];
          const hasUploaded = !!uploadedFiles[doc.id];

          return (
            <div
              key={doc.id}
              className={`p-4 sm:p-5 rounded-2xl border transition-all duration-200 ${
                isChecked
                  ? 'bg-emerald-50/50 dark:bg-emerald-950/20 border-emerald-300 dark:border-emerald-800'
                  : 'bg-white dark:bg-navy-900 border-slate-200 dark:border-navy-700/80 hover:border-slate-300'
              }`}
            >
              <div className="flex items-start gap-3.5">
                <button
                  onClick={() => toggleCheck(doc.id)}
                  className="mt-0.5 shrink-0 focus:outline-none focus:ring-2 focus:ring-teal rounded"
                  aria-label={isChecked ? 'Mark unready' : 'Mark ready'}
                >
                  {isChecked ? (
                    <CheckSquare className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                  ) : (
                    <Square className="w-5 h-5 text-slate-400 hover:text-slate-600" />
                  )}
                </button>

                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                    <h4
                      className={`text-sm font-bold ${
                        isChecked
                          ? 'line-through text-slate-500 dark:text-slate-400'
                          : 'text-navy-900 dark:text-white'
                      }`}
                    >
                      {doc.name}
                    </h4>
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-100 dark:bg-navy-800 text-slate-600 dark:text-slate-300">
                      {doc.category}
                    </span>
                  </div>

                  <p className="text-xs text-slate-600 dark:text-slate-400 mb-2 leading-relaxed">
                    {doc.description}
                  </p>

                  <div className="space-y-1 mb-3">
                    <span className="text-[11px] font-bold text-slate-500 dark:text-slate-400">
                      Acceptable Proofs:
                    </span>
                    <ul className="list-disc list-inside text-xs text-slate-700 dark:text-slate-300 space-y-0.5">
                      {doc.acceptableProofs.map((proof, i) => (
                        <li key={i}>{proof}</li>
                      ))}
                    </ul>
                  </div>

                  {doc.instructions && (
                    <div className="flex items-center gap-1.5 text-[11px] text-teal-700 dark:text-teal-300 bg-teal-50 dark:bg-teal-950/40 p-2 rounded-lg">
                      <Info className="w-3.5 h-3.5 shrink-0" />
                      <span>{doc.instructions}</span>
                    </div>
                  )}

                  {/* Optional Local Preparation File Drop */}
                  <div className="mt-3 pt-3 border-t border-slate-100 dark:border-navy-800 flex items-center justify-between no-print">
                    <label className="cursor-pointer inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-500 hover:text-teal transition-colors">
                      <Upload className="w-3.5 h-3.5" />
                      <span>
                        {hasUploaded ? `Attached: ${uploadedFiles[doc.id]}` : 'Attach personal copy for self-check (local only)'}
                      </span>
                      <input
                        type="file"
                        onChange={(e) => handleFileUpload(doc.id, e)}
                        className="hidden"
                      />
                    </label>
                    {hasUploaded && (
                      <span className="text-[10px] font-bold text-emerald-600">Saved Locally</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Official Government Disclaimer Box */}
      <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200 text-xs flex items-start gap-2.5">
        <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
        <div className="leading-relaxed">
          <strong>Important Citizen Notice:</strong> This checklist tool is for personal preparation. No documents are uploaded to or stored on government servers through this checklist. Final submissions must be completed strictly through the authorized official portals.
        </div>
      </div>
    </div>
  );
};

export default DocumentChecklist;

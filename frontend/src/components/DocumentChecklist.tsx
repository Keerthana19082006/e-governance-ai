import React, { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import confetti from 'canvas-confetti';
import {
  CheckSquare,
  Square,
  Printer,
  ShieldCheck,
  Search,
  Upload,
  AlertCircle,
  Sparkles,
  Info,
  ChevronDown,
} from 'lucide-react';
import { getApiErrorMessage } from '../api/client';
import documentsService from '../services/documentsService';
import servicesService from '../services/servicesService';
import { DocumentItem, GovernmentService } from '../types';
import LoadingSpinner from './LoadingSpinner';
import ErrorState from './ErrorState';
import EmptyState from './EmptyState';

interface DocumentChecklistProps {
  initialServiceId?: string;
}

export const DocumentChecklist: React.FC<DocumentChecklistProps> = ({
  initialServiceId = 'pan-card',
}) => {
  const { t } = useTranslation();
  const [services, setServices] = useState<GovernmentService[]>([]);
  const [selectedServiceId, setSelectedServiceId] = useState(initialServiceId);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [checkedDocIds, setCheckedDocIds] = useState<Record<string, boolean>>({});
  const [docSearch, setDocSearch] = useState('');
  const [uploadedFiles, setUploadedFiles] = useState<Record<string, string>>({});

  const [isLoadingServices, setIsLoadingServices] = useState(true);
  const [isLoadingDocs, setIsLoadingDocs] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const loadServices = useCallback(async () => {
    setIsLoadingServices(true);
    setLoadError(null);
    try {
      const list = await servicesService.getAllServices({ limit: 100 });
      setServices(list);
      if (list.length > 0 && !list.some((s) => s.id === selectedServiceId)) {
        setSelectedServiceId(list[0].id);
      }
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load government services catalog.'));
    } finally {
      setIsLoadingServices(false);
    }
  }, [selectedServiceId]);

  useEffect(() => {
    loadServices();
  }, [loadServices]);

  const loadDocsForSelectedService = useCallback(async (serviceId: string) => {
    if (!serviceId) return;
    setIsLoadingDocs(true);
    setLoadError(null);
    try {
      const result = await documentsService.getDocumentsForService(serviceId);
      setDocs(result);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load required documents from server.'));
      setDocs([]);
    } finally {
      setIsLoadingDocs(false);
    }
  }, []);

  useEffect(() => {
    if (selectedServiceId) {
      loadDocsForSelectedService(selectedServiceId);
    }
  }, [selectedServiceId, loadDocsForSelectedService]);

  useEffect(() => {
    try {
      const savedChecks = localStorage.getItem(`egov_checklist_${selectedServiceId}`);
      setCheckedDocIds(savedChecks ? JSON.parse(savedChecks) : {});
    } catch {
      setCheckedDocIds({});
    }
  }, [selectedServiceId]);

  const currentService = services.find((s) => s.id === selectedServiceId) || services[0];

  const filteredDocs = docs.filter(
    (doc) =>
      doc.name.toLowerCase().includes(docSearch.toLowerCase()) ||
      doc.description.toLowerCase().includes(docSearch.toLowerCase()) ||
      doc.acceptableProofs.some((p) => p.toLowerCase().includes(docSearch.toLowerCase()))
  );

  const toggleCheck = (id: string) => {
    const updated = { ...checkedDocIds, [id]: !checkedDocIds[id] };
    setCheckedDocIds(updated);
    localStorage.setItem(`egov_checklist_${selectedServiceId}`, JSON.stringify(updated));

    const totalCount = docs.length;
    const checkedCount = docs.filter((d) => updated[d.id]).length;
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

  if (isLoadingServices) {
    return <LoadingSpinner message="Loading verified government services and document rules..." />;
  }

  if (loadError && services.length === 0) {
    return <ErrorState title="Backend Unavailable" message={loadError} onRetry={loadServices} />;
  }

  if (services.length === 0) {
    return (
      <EmptyState
        title="No Government Services Found"
        message="No active services are currently available in the database."
      />
    );
  }

  const completedCount = docs.filter((d) => checkedDocIds[d.id]).length;
  const progressPercent = docs.length > 0 ? Math.round((completedCount / docs.length) * 100) : 0;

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
              {services.map((srv) => (
                <option key={srv.id} value={srv.id}>
                  {srv.title}
                </option>
              ))}
            </select>
            <ChevronDown className="w-4 h-4 text-slate-400 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
        </div>

        <button
          onClick={() => window.print()}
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
              {currentService?.title} Checklist
            </h3>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-2xl font-black text-navy-900 dark:text-white">
              {progressPercent}%
            </span>
            <div className="text-right text-xs text-slate-500 dark:text-slate-400">
              <strong className="text-teal font-bold">{completedCount}</strong> of {docs.length} Ready
            </div>
          </div>
        </div>

        <div className="w-full h-3 bg-slate-200 dark:bg-navy-800 rounded-full overflow-hidden p-0.5">
          <div
            className="h-full bg-gradient-to-r from-teal to-emerald-400 rounded-full transition-all duration-500"
            style={{ width: `${progressPercent}%` }}
          />
        </div>

        {progressPercent === 100 && docs.length > 0 && (
          <div className="mt-4 p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-300 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200 text-xs font-semibold flex items-center gap-2 animate-in fade-in">
            <CheckSquare className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>
              Outstanding! You have prepared all required documents for {currentService?.title}.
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
      {isLoadingDocs ? (
        <LoadingSpinner message="Fetching relational document requirements..." />
      ) : loadError ? (
        <ErrorState
          title="Could Not Load Documents"
          message={loadError}
          onRetry={() => loadDocsForSelectedService(selectedServiceId)}
        />
      ) : filteredDocs.length === 0 ? (
        <EmptyState
          title="No Matching Documents"
          message={
            docs.length === 0
              ? 'No structured document items are linked to this service yet.'
              : 'No document rules match your search filter.'
          }
          actionLabel={docSearch ? 'Clear Search' : undefined}
          onAction={docSearch ? () => setDocSearch('') : undefined}
        />
      ) : (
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

                    <div className="mt-3 pt-3 border-t border-slate-100 dark:border-navy-800 flex items-center justify-between no-print">
                      <label className="cursor-pointer inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-500 hover:text-teal transition-colors">
                        <Upload className="w-3.5 h-3.5" />
                        <span>
                          {hasUploaded
                            ? `Attached: ${uploadedFiles[doc.id]}`
                            : 'Attach personal copy for self-check (local only)'}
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
      )}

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

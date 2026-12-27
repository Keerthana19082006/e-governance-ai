import React, { useCallback, useEffect, useState } from 'react';
import { ScrollText, RefreshCw } from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import adminService from '../../services/adminService';
import { AuditLog } from '../../types';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';
import EmptyState from '../../components/EmptyState';

export const AdminLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [entityFilter, setEntityFilter] = useState('');

  const fetchLogs = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const data = await adminService.getLogs({
        limit: 100,
        entityType: entityFilter || undefined,
      });
      setLogs(data);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load administrative audit trail.'));
    } finally {
      setIsLoading(false);
    }
  }, [entityFilter]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white flex items-center gap-2">
            <ScrollText className="w-6 h-6 text-teal" />
            <span>Administrative Audit Logs</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Atomic audit trail of service, document, center, and RBAC changes.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={entityFilter}
            onChange={(e) => setEntityFilter(e.target.value)}
            className="py-2 px-3 rounded-xl border border-slate-200 dark:border-navy-700 bg-white dark:bg-navy-900 text-xs font-semibold outline-none"
          >
            <option value="">All Entities</option>
            <option value="SERVICE">Services</option>
            <option value="DOCUMENT">Documents</option>
            <option value="CENTER">Centers</option>
            <option value="USER">Users</option>
          </select>
          <button
            onClick={fetchLogs}
            className="p-2 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 hover:border-teal"
            title="Refresh logs"
          >
            <RefreshCw className="w-4 h-4 text-teal" />
          </button>
        </div>
      </div>

      {isLoading ? (
        <LoadingSpinner message="Loading audit log entries..." />
      ) : loadError ? (
        <ErrorState title="Unable to Load Audit Logs" message={loadError} onRetry={fetchLogs} />
      ) : logs.length === 0 ? (
        <EmptyState title="No audit events recorded" message="Administrative mutations will appear here." />
      ) : (
        <div className="bg-white dark:bg-navy-900 rounded-2xl border border-slate-200 dark:border-navy-700 shadow-civic overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-navy-800/60 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-100 dark:border-navy-800">
                <tr>
                  <th className="py-3.5 px-4">Timestamp</th>
                  <th className="py-3.5 px-4">Admin</th>
                  <th className="py-3.5 px-4">Action</th>
                  <th className="py-3.5 px-4">Entity</th>
                  <th className="py-3.5 px-4">IP / Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-navy-800 font-medium text-navy-900 dark:text-slate-200">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/50 dark:hover:bg-navy-800/40">
                    <td className="py-3.5 px-4 whitespace-nowrap text-slate-500">
                      {new Date(log.createdAt).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4">{log.adminEmail}</td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-teal-50 text-teal-700 border border-teal-200">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      {log.entityType} {log.entityId ? `(${log.entityId})` : ''}
                    </td>
                    <td className="py-3.5 px-4 text-[11px] text-slate-500">
                      <div>{log.ipAddress || 'unknown'}</div>
                      <div className="truncate max-w-xs font-mono text-[10px]">
                        {JSON.stringify(log.details)}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminLogsPage;


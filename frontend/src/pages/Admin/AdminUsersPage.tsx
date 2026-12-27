import React, { useCallback, useEffect, useState } from 'react';
import { Search, Shield, UserCheck, UserX } from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import { useAuth } from '../../context/useAuth';
import { useToast } from '../../context/ToastContext';
import adminService from '../../services/adminService';
import { User, UserRole } from '../../types';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';
import EmptyState from '../../components/EmptyState';

export const AdminUsersPage: React.FC = () => {
  const { user: currentAdmin } = useAuth();
  const { success, error: showError } = useToast();
  const [users, setUsers] = useState<User[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [filterRole, setFilterRole] = useState<'all' | 'citizen' | 'admin'>('all');

  const fetchUsers = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const list = await adminService.getUsers({
        q: search.trim() || undefined,
        role: filterRole,
        limit: 100,
      });
      setUsers(list);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load user registry.'));
    } finally {
      setIsLoading(false);
    }
  }, [search, filterRole]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchUsers();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchUsers]);

  const handleRoleToggle = async (target: User) => {
    const nextRole: UserRole = target.role === 'admin' ? 'citizen' : 'admin';
    if (!window.confirm(`Change role for "${target.email}" to ${nextRole.toUpperCase()}?`)) {
      return;
    }
    try {
      const updated = await adminService.updateUserRole(target.id, nextRole);
      setUsers((prev) => prev.map((u) => (u.id === target.id ? updated : u)));
      success(`Role for ${target.email} updated to ${nextRole}.`);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to update user role.'));
    }
  };

  const handleStatusToggle = async (target: User) => {
    const nextActive = !(target.isActive ?? true);
    if (
      !window.confirm(
        `${nextActive ? 'Activate' : 'Deactivate'} account for "${target.email}"?`
      )
    ) {
      return;
    }
    try {
      const updated = await adminService.updateUserStatus(target.id, nextActive);
      setUsers((prev) => prev.map((u) => (u.id === target.id ? updated : u)));
      success(`Account ${target.email} ${nextActive ? 'activated' : 'deactivated'}.`);
    } catch (err) {
      showError(getApiErrorMessage(err, 'Failed to update account status.'));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
          Citizen &amp; Administrator Registry
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Server-verified accounts, role-based access control, and active status management.
        </p>
      </div>

      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, email, or state..."
            className="w-full pl-10 pr-4 py-2 rounded-xl text-xs bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 outline-none focus:border-teal"
          />
        </div>

        <div className="flex items-center gap-2">
          {(['all', 'citizen', 'admin'] as const).map((r) => (
            <button
              key={r}
              onClick={() => setFilterRole(r)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all ${
                filterRole === r
                  ? 'bg-navy-900 dark:bg-teal text-white shadow-sm'
                  : 'bg-white dark:bg-navy-900 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-navy-700 hover:bg-slate-50'
              }`}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <LoadingSpinner message="Loading user registry from database..." />
      ) : loadError ? (
        <ErrorState title="Unable to Load Users" message={loadError} onRetry={fetchUsers} />
      ) : users.length === 0 ? (
        <EmptyState title="No users found" message="No registered users match your query." />
      ) : (
        <div className="bg-white dark:bg-navy-900 rounded-2xl border border-slate-200 dark:border-navy-700 shadow-civic overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-navy-800/60 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-100 dark:border-navy-800">
                <tr>
                  <th className="py-3.5 px-4">User</th>
                  <th className="py-3.5 px-4">Provider / Role</th>
                  <th className="py-3.5 px-4">State / Status</th>
                  <th className="py-3.5 px-4">Saved</th>
                  <th className="py-3.5 px-4">Created</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-navy-800 font-medium text-navy-900 dark:text-slate-200">
                {users.map((u) => {
                  const isSelf = currentAdmin?.id === u.id;
                  const active = u.isActive ?? true;
                  return (
                    <tr key={u.id} className="hover:bg-slate-50/50 dark:hover:bg-navy-800/40 transition-colors">
                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-2.5">
                          <div className="w-8 h-8 rounded-full bg-teal/15 text-teal flex items-center justify-center font-bold">
                            {u.name.charAt(0)}
                          </div>
                          <div>
                            <div className="font-bold">{u.name}</div>
                            <div className="text-[10px] text-slate-400">{u.email}</div>
                          </div>
                        </div>
                      </td>
                      <td className="py-3.5 px-4 space-x-1.5">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                            u.role === 'admin'
                              ? 'bg-gold/20 text-gold-800 dark:text-gold-300 border border-gold/40'
                              : 'bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300 border border-teal-200'
                          }`}
                        >
                          {u.role}
                        </span>
                        <span className="text-[10px] text-slate-400 uppercase">
                          {u.authProvider || 'email'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <div>{u.state || 'India'}</div>
                        <div className={`text-[10px] font-bold ${active ? 'text-emerald-600' : 'text-rose-500'}`}>
                          {active ? 'Active' : 'Inactive'}
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="font-bold text-teal">{u.savedServiceIds.length}</span>
                      </td>
                      <td className="py-3.5 px-4 text-slate-400">
                        {new Date(u.createdAt).toLocaleDateString()}
                      </td>
                      <td className="py-3.5 px-4 text-right space-x-1">
                        <button
                          onClick={() => handleRoleToggle(u)}
                          disabled={isSelf}
                          className="p-1.5 text-slate-400 hover:text-gold-600 disabled:opacity-30 rounded-lg hover:bg-gold/10 transition-colors"
                          title={isSelf ? 'Cannot alter own role' : 'Toggle admin/citizen role'}
                        >
                          <Shield className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleStatusToggle(u)}
                          disabled={isSelf}
                          className="p-1.5 text-slate-400 hover:text-rose-600 disabled:opacity-30 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
                          title={isSelf ? 'Cannot deactivate self' : active ? 'Deactivate user' : 'Activate user'}
                        >
                          {active ? <UserX className="w-4 h-4" /> : <UserCheck className="w-4 h-4" />}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminUsersPage;

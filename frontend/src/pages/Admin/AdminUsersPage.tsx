import React, { useState } from 'react';
import { Users, Search, Shield, User, Mail, Calendar, CheckCircle2 } from 'lucide-react';
import { User as UserType } from '../../types';

const INITIAL_USERS: UserType[] = [
  {
    id: 'usr-1',
    name: 'Ananya Sharma',
    email: 'citizen@egov.gov.in',
    role: 'citizen',
    phone: '+91 98765 43210',
    state: 'Tamil Nadu',
    savedServiceIds: ['pan-card', 'passport'],
    createdAt: '2026-01-15T10:00:00Z',
  },
  {
    id: 'usr-2',
    name: 'Rajesh Ramanathan (IAS)',
    email: 'admin@egov.gov.in',
    role: 'admin',
    phone: '+91 94440 12345',
    state: 'National Portal Admin',
    savedServiceIds: [],
    createdAt: '2025-06-01T09:00:00Z',
  },
  {
    id: 'usr-3',
    name: 'Karthik Venkatesh',
    email: 'karthik.v@domain.org',
    role: 'citizen',
    phone: '+91 98401 23456',
    state: 'Tamil Nadu',
    savedServiceIds: ['aadhaar-update', 'voter-id'],
    createdAt: '2026-02-10T14:30:00Z',
  },
  {
    id: 'usr-4',
    name: 'Priya Sundaram',
    email: 'priya.s@mail.in',
    role: 'citizen',
    phone: '+91 99620 54321',
    state: 'Karnataka',
    savedServiceIds: ['passport'],
    createdAt: '2026-02-22T11:15:00Z',
  },
  {
    id: 'usr-5',
    name: 'Suresh Kumar',
    email: 'suresh.k@citizen.in',
    role: 'citizen',
    phone: '+91 91760 99887',
    state: 'Telangana',
    savedServiceIds: ['pan-card'],
    createdAt: '2026-03-01T16:45:00Z',
  },
];

export const AdminUsersPage: React.FC = () => {
  const [users, setUsers] = useState<UserType[]>(INITIAL_USERS);
  const [search, setSearch] = useState('');
  const [filterRole, setFilterRole] = useState<'all' | 'citizen' | 'admin'>('all');

  const filteredUsers = users.filter((u) => {
    const matchesRole = filterRole === 'all' || u.role === filterRole;
    const matchesSearch =
      u.name.toLowerCase().includes(search.toLowerCase()) ||
      u.email.toLowerCase().includes(search.toLowerCase()) ||
      (u.state && u.state.toLowerCase().includes(search.toLowerCase()));
    return matchesRole && matchesSearch;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
          Citizen & Administrator Registry
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Monitor citizen accounts, assigned roles, and activity records.
        </p>
      </div>

      {/* Search and Filters */}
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

      {/* Users Table */}
      <div className="bg-white dark:bg-navy-900 rounded-2xl border border-slate-200 dark:border-navy-700 shadow-civic overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-navy-800/60 text-slate-400 font-bold uppercase tracking-wider border-b border-slate-100 dark:border-navy-800">
              <tr>
                <th className="py-3.5 px-4">User</th>
                <th className="py-3.5 px-4">Role</th>
                <th className="py-3.5 px-4">State / UT</th>
                <th className="py-3.5 px-4">Saved Services</th>
                <th className="py-3.5 px-4">Registration Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-navy-800 font-medium text-navy-900 dark:text-slate-200">
              {filteredUsers.map((u) => (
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
                  <td className="py-3.5 px-4">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                        u.role === 'admin'
                          ? 'bg-gold/20 text-gold-800 dark:text-gold-300 border border-gold/40'
                          : 'bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300 border border-teal-200'
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="py-3.5 px-4">{u.state || 'India'}</td>
                  <td className="py-3.5 px-4">
                    <span className="font-bold text-teal">{u.savedServiceIds.length}</span> services
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    {new Date(u.createdAt).toLocaleDateString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default AdminUsersPage;

import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  Layers,
  FileCheck2,
  Bot,
  MapPin,
  TrendingUp,
  Plus,
  ShieldCheck,
  CheckCircle2,
  ArrowRight
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';
import { MOCK_ADMIN_STATS } from '../../api/mockData';
import { AdminStats } from '../../types';
import adminService from '../../services/adminService';
import LoadingSpinner from '../../components/LoadingSpinner';

const COLORS = ['#00A6A6', '#F4B942', '#3B82F6', '#10B981', '#8B5CF6'];

export const AdminDashboardPage: React.FC = () => {
  const [stats, setStats] = useState<AdminStats>(MOCK_ADMIN_STATS);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await adminService.getStats();
        setStats(data);
      } finally {
        setIsLoading(false);
      }
    };
    fetchStats();
  }, []);

  if (isLoading) {
    return <LoadingSpinner message="Aggregating system administration metrics..." />;
  }

  const statCards = [
    {
      label: 'Registered Citizens',
      value: stats.totalUsers.toLocaleString(),
      change: '+14% this month',
      icon: Users,
      color: 'text-blue-500 bg-blue-50 dark:bg-blue-950/50',
    },
    {
      label: 'Cataloged Services',
      value: stats.totalServices,
      change: '100% verified',
      icon: Layers,
      color: 'text-teal bg-teal-50 dark:bg-teal-950/50',
    },
    {
      label: 'Document Requirements',
      value: stats.totalDocuments,
      change: 'Mapped across schemes',
      icon: FileCheck2,
      color: 'text-amber-500 bg-amber-50 dark:bg-amber-950/50',
    },
    {
      label: 'Chatbot Inquiries',
      value: stats.totalQueries.toLocaleString(),
      change: `${stats.resolutionRate}% resolution rate`,
      icon: Bot,
      color: 'text-emerald-500 bg-emerald-50 dark:bg-emerald-950/50',
    },
  ];

  return (
    <div className="space-y-8">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-navy-900 dark:text-white tracking-tight">
              Administrative Control Panel
            </h1>
            <span className="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider bg-gold/20 text-gold-800 dark:text-gold-300 rounded border border-gold/40">
              Live Production
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Real-time citizen engagement, service usage analytics, and portal status.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link
            to="/admin/services"
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal hover:bg-teal-600 text-white text-xs font-bold shadow-sm transition-all active:scale-95"
          >
            <Plus className="w-4 h-4" />
            <span>Add Service</span>
          </Link>
        </div>
      </div>

      {/* 4 Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card, idx) => {
          const Icon = card.icon;
          return (
            <div
              key={idx}
              className="p-5 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700/80 shadow-civic space-y-3"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                  {card.label}
                </span>
                <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${card.color}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div>
                <div className="text-2xl font-black text-navy-900 dark:text-white tracking-tight">
                  {card.value}
                </div>
                <div className="text-[11px] font-semibold text-teal flex items-center gap-1 mt-1">
                  <TrendingUp className="w-3 h-3" />
                  <span>{card.change}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Analytics Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Monthly Trend Area Chart */}
        <div className="lg:col-span-7 p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-navy-900 dark:text-white">
                Monthly Citizen Inquiries & Resolution
              </h3>
              <p className="text-xs text-slate-400">
                AI chatbot interactions vs resolved inquiries
              </p>
            </div>
            <span className="text-xs font-bold text-teal bg-teal-50 dark:bg-teal-950 px-2 py-1 rounded-lg border border-teal-200">
              6-Month Trend
            </span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats.queriesByMonth}>
                <defs>
                  <linearGradient id="colorQueries" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#00A6A6" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#00A6A6" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorResolved" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#F4B942" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#F4B942" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" opacity={0.5} />
                <XAxis dataKey="month" tickLine={false} tick={{ fontSize: 11 }} />
                <YAxis tickLine={false} tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#102A43',
                    borderRadius: '12px',
                    border: 'none',
                    color: '#fff',
                    fontSize: '12px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="queries"
                  stroke="#00A6A6"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#colorQueries)"
                  name="Inquiries"
                />
                <Area
                  type="monotone"
                  dataKey="resolved"
                  stroke="#F4B942"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#colorResolved)"
                  name="Resolved"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Services by Category Pie Chart */}
        <div className="lg:col-span-5 p-6 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic space-y-4">
          <div>
            <h3 className="text-sm font-bold text-navy-900 dark:text-white">
              Service Catalog Breakdown
            </h3>
            <p className="text-xs text-slate-400">
              Distribution of mapped public services
            </p>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={stats.servicesByCategory}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {stats.servicesByCategory.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#102A43',
                    borderRadius: '12px',
                    border: 'none',
                    color: '#fff',
                    fontSize: '12px',
                  }}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: '11px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Quick Navigation Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Link
          to="/admin/services"
          className="p-5 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic hover:border-teal transition-all flex items-center justify-between group"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-teal-50 dark:bg-teal-950/60 text-teal flex items-center justify-center">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-navy-900 dark:text-white">
                Manage Services
              </h4>
              <p className="text-[11px] text-slate-400">
                Add, edit, or remove catalog services
              </p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-teal group-hover:translate-x-1 transition-all" />
        </Link>

        <Link
          to="/admin/centers"
          className="p-5 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic hover:border-teal transition-all flex items-center justify-between group"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-500 flex items-center justify-center">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-navy-900 dark:text-white">
                Service Centers
              </h4>
              <p className="text-[11px] text-slate-400">
                Update kiosks, coordinates & contacts
              </p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-teal group-hover:translate-x-1 transition-all" />
        </Link>

        <Link
          to="/admin/users"
          className="p-5 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic hover:border-teal transition-all flex items-center justify-between group"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-amber-50 dark:bg-amber-950/60 text-amber-500 flex items-center justify-center">
              <Users className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-navy-900 dark:text-white">
                User Registry
              </h4>
              <p className="text-[11px] text-slate-400">
                View registered citizens & role access
              </p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-teal group-hover:translate-x-1 transition-all" />
        </Link>
      </div>
    </div>
  );
};

export default AdminDashboardPage;

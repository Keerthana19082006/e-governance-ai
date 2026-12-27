import React from 'react';
import { NavLink, Link, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Layers,
  MapPin,
  FileCheck2,
  Users,
  ScrollText,
  ShieldCheck,
  ArrowLeft,
  LogOut
} from 'lucide-react';
import { useAuth } from '../context/useAuth';

export const AdminSidebar: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    navigate('/', { replace: true });
    await logout();
  };

  const links = [
    { to: '/admin', label: 'Overview & Metrics', icon: LayoutDashboard, end: true },
    { to: '/admin/services', label: 'Services Catalog', icon: Layers },
    { to: '/admin/documents', label: 'Document Rules', icon: FileCheck2 },
    { to: '/admin/centers', label: 'Service Centers', icon: MapPin },
    { to: '/admin/users', label: 'Citizens & Admins', icon: Users },
    { to: '/admin/logs', label: 'Audit Logs', icon: ScrollText },
  ];

  return (
    <aside className="w-64 bg-navy-950 text-slate-300 min-h-screen flex flex-col justify-between border-r border-navy-800 p-4 shrink-0">
      <div>
        {/* Brand */}
        <div className="flex items-center gap-3 px-3 py-4 mb-4 border-b border-navy-800">
          <div className="w-10 h-10 rounded-xl bg-teal text-white flex items-center justify-center shadow-md">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h3 className="font-extrabold text-sm text-white tracking-tight">
              Civic Admin
            </h3>
            <span className="text-[10px] uppercase font-bold text-gold tracking-wider">
              Control Panel
            </span>
          </div>
        </div>

        {/* Back to Citizen Portal */}
        <Link
          to="/"
          className="flex items-center gap-2 px-3 py-2 text-xs font-semibold text-slate-400 hover:text-white rounded-xl hover:bg-navy-900 transition-colors mb-4"
        >
          <ArrowLeft className="w-4 h-4 text-teal" />
          <span>Exit to Public Portal</span>
        </Link>

        {/* Admin Navigation */}
        <nav className="space-y-1">
          {links.map((link) => {
            const Icon = link.icon;
            return (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-bold transition-all ${
                    isActive
                      ? 'bg-teal text-white shadow-md'
                      : 'text-slate-400 hover:text-white hover:bg-navy-900'
                  }`
                }
              >
                <Icon className="w-4 h-4" />
                <span>{link.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Admin User Footer Profile */}
      <div className="pt-4 border-t border-navy-800 space-y-3">
        <div className="px-3 py-2 rounded-xl bg-navy-900/80 border border-navy-800">
          <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            Authenticated Admin
          </div>
          <div className="text-xs font-bold text-white truncate">
            {user?.name || 'Administrator'}
          </div>
          <div className="text-[11px] text-teal truncate">
            {user?.email}
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 text-xs font-bold text-rose-400 hover:text-rose-300 hover:bg-rose-950/40 rounded-xl transition-all"
        >
          <LogOut className="w-4 h-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  );
};

export default AdminSidebar;

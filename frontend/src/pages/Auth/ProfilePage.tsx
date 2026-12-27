import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Mail,
  MapPin,
  Calendar,
  Bookmark,
  FileCheck2,
  LogOut,
  Shield,
  ArrowRight,
  Bot,
} from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import { useAuth } from '../../context/useAuth';
import servicesService from '../../services/servicesService';
import { GovernmentService } from '../../types';
import ServiceCard from '../../components/ServiceCard';
import LoadingSpinner from '../../components/LoadingSpinner';
import ErrorState from '../../components/ErrorState';

export const ProfilePage: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [allServices, setAllServices] = useState<GovernmentService[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [avatarFailed, setAvatarFailed] = useState(false);

  const loadServices = async () => {
    setIsLoading(true);
    setLoadError(null);
    try {
      const list = await servicesService.getAllServices({ limit: 100 });
      setAllServices(list);
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load saved services from server.'));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadServices();
  }, []);

  if (!user) {
    return null;
  }

  const savedServices = allServices.filter((s) => user.savedServiceIds.includes(s.id));

  const handleLogout = async () => {
    navigate('/', { replace: true });
    await logout();
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 lg:py-16 space-y-8">
      {/* Profile Header Card */}
      <div className="p-6 sm:p-8 rounded-3xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic flex flex-col sm:flex-row items-center sm:items-start justify-between gap-6 text-center sm:text-left">
        <div className="flex flex-col sm:flex-row items-center gap-5">
          {user.avatarUrl && !avatarFailed ? (
            <img
              src={user.avatarUrl}
              alt={user.name}
              referrerPolicy="no-referrer"
              onError={() => setAvatarFailed(true)}
              className="w-20 h-20 rounded-3xl object-cover shadow-lg ring-4 ring-teal/20"
            />
          ) : (
            <div className="w-20 h-20 rounded-3xl bg-gradient-to-tr from-teal to-teal-400 text-white flex items-center justify-center font-extrabold text-2xl shadow-lg ring-4 ring-teal/20">
              {user.name.charAt(0)}
            </div>
          )}
          <div className="space-y-1">
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
              <h1 className="text-xl sm:text-2xl font-black text-navy-900 dark:text-white">
                {user.name}
              </h1>
              <span
                className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider ${
                  user.role === 'admin'
                    ? 'bg-gold/20 text-gold-700 dark:text-gold-300 border border-gold/40'
                    : 'bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300 border border-teal-200'
                }`}
              >
                {user.role}
              </span>
              {user.authProvider === 'google' && (
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 dark:bg-navy-800 dark:text-slate-300 border border-slate-200 dark:border-navy-700">
                  Google
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-4 text-xs text-slate-500 dark:text-slate-400 pt-1">
              <div className="flex items-center gap-1.5">
                <Mail className="w-3.5 h-3.5 text-teal" />
                <span>{user.email}</span>
              </div>
              {user.state && (
                <div className="flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-teal" />
                  <span>{user.state}</span>
                </div>
              )}
              <div className="flex items-center gap-1.5">
                <Calendar className="w-3.5 h-3.5 text-teal" />
                <span>Member since {new Date(user.createdAt).toLocaleDateString()}</span>
              </div>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {user.role === 'admin' && (
            <Link
              to="/admin"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gold/15 text-gold-800 dark:text-gold-200 border border-gold/40 hover:bg-gold/25 text-xs font-bold transition-all"
            >
              <Shield className="w-4 h-4" />
              <span>Admin Panel</span>
            </Link>
          )}

          <button
            onClick={handleLogout}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-rose-50 text-slate-700 hover:text-rose-600 dark:bg-navy-800 dark:hover:bg-rose-950/40 dark:text-slate-300 text-xs font-bold transition-all"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign Out</span>
          </button>
        </div>
      </div>

      {/* Quick Citizen Activity Tiles */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Link
          to="/documents"
          className="p-5 rounded-2xl bg-gradient-to-br from-mint-50 to-white dark:from-navy-900 dark:to-navy-800 border border-teal/20 shadow-civic hover:shadow-civic-lg transition-all group"
        >
          <div className="w-10 h-10 rounded-xl bg-teal/15 text-teal flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
            <FileCheck2 className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
            Active Checklists
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Open self-service preparation checklists for government forms.
          </p>
        </Link>

        <Link
          to="/centers"
          className="p-5 rounded-2xl bg-gradient-to-br from-blue-50 to-white dark:from-navy-900 dark:to-navy-800 border border-blue-200/40 shadow-civic hover:shadow-civic-lg transition-all group"
        >
          <div className="w-10 h-10 rounded-xl bg-blue-100 text-blue-600 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
            <MapPin className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
            Nearby Service Centers
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Find CSCs, Aadhaar kendras, and Taluk offices near your location.
          </p>
        </Link>

        <Link
          to="/chatbot"
          className="p-5 rounded-2xl bg-gradient-to-br from-gold/10 to-white dark:from-navy-900 dark:to-navy-800 border border-gold/30 shadow-civic hover:shadow-civic-lg transition-all group"
        >
          <div className="w-10 h-10 rounded-xl bg-gold/20 text-gold-700 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform">
            <Bot className="w-5 h-5" />
          </div>
          <h3 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
            AI Assistant Help
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Ask any questions in Tamil, English, Telugu, or Hindi.
          </p>
        </Link>
      </div>

      {/* Bookmarked Services Section */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bookmark className="w-5 h-5 text-gold fill-gold" />
            <h2 className="text-lg font-bold text-navy-900 dark:text-white">
              Saved Government Services ({savedServices.length})
            </h2>
          </div>
          <Link to="/services" className="text-xs font-bold text-teal hover:underline flex items-center gap-1">
            <span>Browse more</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {isLoading ? (
          <LoadingSpinner message="Loading bookmarked services..." />
        ) : loadError ? (
          <ErrorState title="Could Not Load Bookmarks" message={loadError} onRetry={loadServices} />
        ) : savedServices.length === 0 ? (
          <div className="p-8 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 text-center space-y-3">
            <Bookmark className="w-8 h-8 text-slate-300 dark:text-slate-600 mx-auto" />
            <h3 className="text-sm font-bold text-navy-900 dark:text-white">
              No saved services yet
            </h3>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              Click the bookmark icon on any government service card to keep quick access here.
            </p>
            <Link
              to="/services"
              className="inline-block mt-2 px-4 py-2 bg-teal text-white rounded-xl text-xs font-bold"
            >
              Explore Services Directory
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {savedServices.map((service) => (
              <ServiceCard key={service.id} service={service} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ProfilePage;

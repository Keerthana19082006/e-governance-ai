import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Search,
  SlidersHorizontal,
  X,
  CreditCard,
  FileCheck2,
  Car,
  HeartPulse,
  Briefcase,
  GraduationCap,
  Layers
} from 'lucide-react';
import ServiceCard from '../../components/ServiceCard';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import ErrorState from '../../components/ErrorState';
import servicesService from '../../services/servicesService';
import { GovernmentService, ServiceCategory } from '../../types';

export const ServicesPage: React.FC = () => {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();

  const initialQuery = searchParams.get('q') || '';
  const initialCategory = (searchParams.get('category') as ServiceCategory | 'all') || 'all';

  const [searchQuery, setSearchQuery] = useState(initialQuery);
  const [selectedCategory, setSelectedCategory] = useState<ServiceCategory | 'all'>(initialCategory);
  const [services, setServices] = useState<GovernmentService[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isError, setIsError] = useState(false);
  const [visibleCount, setVisibleCount] = useState(6);

  const categories = [
    { id: 'all', label: t('services.categoryAll'), icon: Layers },
    { id: 'identity', label: t('services.categoryIdentity'), icon: CreditCard },
    { id: 'certificates', label: t('services.categoryCertificates'), icon: FileCheck2 },
    { id: 'welfare', label: t('services.categoryWelfare'), icon: HeartPulse },
    { id: 'transport', label: t('services.categoryTransport'), icon: Car },
    { id: 'business', label: t('services.categoryBusiness'), icon: Briefcase },
    { id: 'education', label: t('services.categoryEducation'), icon: GraduationCap },
  ];

  const fetchServices = async () => {
    setIsLoading(true);
    setIsError(false);
    try {
      const data = await servicesService.searchServices(searchQuery, selectedCategory);
      setServices(data);
    } catch {
      setIsError(true);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchServices();
    // Update URL query parameters
    const params: Record<string, string> = {};
    if (searchQuery) params.q = searchQuery;
    if (selectedCategory !== 'all') params.category = selectedCategory;
    setSearchParams(params, { replace: true });
  }, [searchQuery, selectedCategory]);

  const handleCategorySelect = (catId: ServiceCategory | 'all') => {
    setSelectedCategory(catId);
    setVisibleCount(6);
  };

  const clearFilters = () => {
    setSearchQuery('');
    setSelectedCategory('all');
    setVisibleCount(6);
  };

  const displayedServices = services.slice(0, visibleCount);
  const hasMore = visibleCount < services.length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 lg:py-16 space-y-8">
      {/* Header */}
      <div className="text-center max-w-3xl mx-auto space-y-3">
        <h1 className="text-3xl sm:text-4xl font-extrabold text-navy-900 dark:text-white tracking-tight">
          {t('services.title')}
        </h1>
        <p className="text-sm sm:text-base text-slate-600 dark:text-slate-300">
          {t('services.subtitle')}
        </p>
      </div>

      {/* Search & Filter Controls */}
      <div className="space-y-4">
        <div className="relative max-w-2xl mx-auto">
          <Search className="w-5 h-5 text-teal absolute left-4 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={t('services.search')}
            className="w-full pl-12 pr-10 py-3.5 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic text-navy-900 dark:text-white placeholder:text-slate-400 text-sm font-medium outline-none focus:border-teal focus:ring-2 focus:ring-teal/20"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-3.5 top-1/2 -translate-y-1/2 p-1 text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Category Pills */}
        <div className="flex items-center justify-start sm:justify-center gap-2 overflow-x-auto pb-2 scrollbar-none">
          {categories.map((cat) => {
            const Icon = cat.icon;
            const isSelected = selectedCategory === cat.id;
            return (
              <button
                key={cat.id}
                onClick={() => handleCategorySelect(cat.id as ServiceCategory | 'all')}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all ${
                  isSelected
                    ? 'bg-teal text-white shadow-md shadow-teal/25'
                    : 'bg-white dark:bg-navy-900 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-navy-700 hover:bg-slate-50 dark:hover:bg-navy-800'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{cat.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Results Meta */}
      <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 px-1 border-b border-slate-200 dark:border-navy-800 pb-3">
        <span>
          Showing <strong className="text-navy-900 dark:text-white font-bold">{displayedServices.length}</strong> of{' '}
          <strong className="text-navy-900 dark:text-white font-bold">{services.length}</strong> verified public services
        </span>

        {(searchQuery || selectedCategory !== 'all') && (
          <button
            onClick={clearFilters}
            className="text-xs font-bold text-teal hover:underline flex items-center gap-1"
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
            <span>Reset Filters</span>
          </button>
        )}
      </div>

      {/* Main Content State Rendering */}
      {isLoading ? (
        <LoadingSpinner message="Searching verified government services directory..." />
      ) : isError ? (
        <ErrorState onRetry={fetchServices} />
      ) : services.length === 0 ? (
        <EmptyState
          title="No services match your criteria"
          message="Try using broader search terms or browse all categories."
          actionLabel="Clear Filters"
          onAction={clearFilters}
        />
      ) : (
        <div className="space-y-8">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {displayedServices.map((service) => (
              <ServiceCard key={service.id} service={service} />
            ))}
          </div>

          {/* Load More Pagination */}
          {hasMore && (
            <div className="text-center pt-4">
              <button
                onClick={() => setVisibleCount((prev) => prev + 6)}
                className="px-6 py-3 rounded-xl bg-white dark:bg-navy-900 hover:bg-slate-50 dark:hover:bg-navy-800 text-navy-900 dark:text-white border border-slate-200 dark:border-navy-700 shadow-sm text-xs font-bold transition-all"
              >
                Load More Services ({services.length - visibleCount} remaining)
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ServicesPage;

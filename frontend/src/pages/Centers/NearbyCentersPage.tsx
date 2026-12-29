import React, { useState, useEffect, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Search,
  Filter,
  Loader2,
  Sparkles,
  SlidersHorizontal,
  Compass,
  Check,
  Clock,
  Phone,
  ExternalLink,
  MapPin,
  RefreshCw
} from 'lucide-react';
import { getApiErrorMessage } from '../../api/client';
import MapView from '../../components/MapView';
import LocationAutocomplete from '../../components/LocationAutocomplete';
import LoadingSpinner from '../../components/LoadingSpinner';
import EmptyState from '../../components/EmptyState';
import ErrorState from '../../components/ErrorState';
import centersService from '../../services/centersService';
import locationService, { UserLocation } from '../../services/locationService';
import { ServiceCenter, CenterType } from '../../types';
import { useToast } from '../../context/ToastContext';

interface QuickTownPreset {
  id: string;
  name: string;
  lat: number;
  lng: number;
}

// Quick towns including local districts and state regions
const QUICK_TOWNS: QuickTownPreset[] = [
  { id: 'koothanallur', name: 'Koothanallur / Tiruvarur', lat: 10.7012, lng: 79.5345 },
  { id: 'mannargudi', name: 'Mannargudi', lat: 10.6658, lng: 79.4443 },
  { id: 'thanjavur', name: 'Thanjavur', lat: 10.7870, lng: 79.1378 },
  { id: 'kumbakonam', name: 'Kumbakonam', lat: 10.9601, lng: 79.3845 },
  { id: 'trichy', name: 'Tiruchirappalli', lat: 10.7905, lng: 78.6917 },
  { id: 'coimbatore', name: 'Coimbatore', lat: 11.0168, lng: 76.9558 },
  { id: 'madurai', name: 'Madurai', lat: 9.9252, lng: 78.1198 },
  { id: 'chennai', name: 'Chennai', lat: 13.0827, lng: 80.2707 },
  { id: 'bengaluru', name: 'Bengaluru', lat: 12.9716, lng: 77.5946 },
  { id: 'hyderabad', name: 'Hyderabad', lat: 17.3850, lng: 78.4867 },
];

export const NearbyCentersPage: React.FC = () => {
  const { t } = useTranslation();
  const { info, error } = useToast();

  const [activeLocation, setActiveLocation] = useState<UserLocation | null>(null);
  const [locationRequired, setLocationRequired] = useState(false);

  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const [selectedType, setSelectedType] = useState<CenterType | 'all'>('all');
  const [selectedRadius, setSelectedRadius] = useState<number | 'all'>(50);

  const [centers, setCenters] = useState<ServiceCenter[]>([]);
  const [selectedCenter, setSelectedCenter] = useState<ServiceCenter | null>(null);
  const [isLocating, setIsLocating] = useState(false);
  const [isInitialLoading, setIsInitialLoading] = useState(true);
  const [isSearching, setIsSearching] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Debounce search query
  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedQuery(searchQuery);
    }, 250);
    return () => clearTimeout(handler);
  }, [searchQuery]);

  const centerTypes = [
    { id: 'all', label: t('centers.filterAll') },
    { id: 'aadhaar', label: t('centers.filterAadhaar') },
    { id: 'csc', label: t('centers.filterCSC') },
    { id: 'passport', label: t('centers.filterPassport') },
    { id: 'eseva', label: t('centers.filterEseva') },
  ];

  const radiusOptions = [
    { id: 'all', label: 'All Distances' },
    { id: 15, label: 'Within 15 km' },
    { id: 30, label: 'Within 30 km' },
    { id: 50, label: 'Within 50 km' },
    { id: 100, label: 'Within 100 km' },
  ];

  // Auto-detect user location on mount (GPS or public IP geolocation)
  const handleDetectLocation = useCallback(async () => {
    setIsLocating(true);
    try {
      const loc = await locationService.detectLocation();
      if (loc) {
        setActiveLocation(loc);
        setLocationRequired(false);
        localStorage.setItem('egov_selected_location', JSON.stringify(loc));
        info(`Location detected: ${loc.label}. Nearest centers updated.`);
      } else {
        setActiveLocation(null);
        setLocationRequired(true);
        setCenters([]);
        setIsInitialLoading(false);
        info('Location access denied or unavailable. Enter your city, district, or PIN code manually.');
      }
    } catch {
      setLocationRequired(true);
      setIsInitialLoading(false);
      error('Could not detect location. Please enter your city, district, or PIN code.');
    } finally {
      setIsLocating(false);
    }
  }, [info, error]);

  useEffect(() => {
    const saved = localStorage.getItem('egov_selected_location');
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        if (typeof parsed.lat === 'number' && typeof parsed.lng === 'number') {
          setActiveLocation(parsed);
          setLocationRequired(false);
          return;
        }
      } catch {
        // Continue
      }
    }
    handleDetectLocation();
  }, [handleDetectLocation]);

  // Fetch and sort centers based on active location or explicit manual search
  const fetchCenters = async (isFirst = false) => {
    if (!activeLocation && !debouncedQuery.trim()) {
      setCenters([]);
      setIsInitialLoading(false);
      setIsSearching(false);
      return;
    }

    if (isFirst) {
      setIsInitialLoading(true);
    } else {
      setIsSearching(true);
    }
    setLoadError(null);

    try {
      const coords = activeLocation
        ? { lat: activeLocation.lat, lng: activeLocation.lng }
        : undefined;
      const radiusKm =
        coords && typeof selectedRadius === 'number' ? selectedRadius : undefined;
      const data = await centersService.filterCenters(
        debouncedQuery,
        selectedType,
        coords,
        radiusKm
      );
      setCenters(data);

      if (data.length > 0) {
        setSelectedCenter((prev) => {
          if (prev && data.some((c) => c.id === prev.id)) {
            return prev;
          }
          return data[0];
        });
      } else {
        setSelectedCenter(null);
      }
    } catch (err) {
      setLoadError(getApiErrorMessage(err, 'Unable to load nearby service centers.'));
      setCenters([]);
    } finally {
      setIsInitialLoading(false);
      setIsSearching(false);
    }
  };

  useEffect(() => {
    fetchCenters(centers.length === 0 && isInitialLoading);
  }, [debouncedQuery, selectedType, selectedRadius, activeLocation]);

  const handleSelectLocation = (loc: UserLocation) => {
    setActiveLocation(loc);
    setLocationRequired(false);
    localStorage.setItem('egov_selected_location', JSON.stringify(loc));
    info(`Location set to ${loc.label}. Nearest centers loaded.`);
  };

  const handleQuickTown = (preset: QuickTownPreset) => {
    const loc: UserLocation = {
      label: preset.name,
      lat: preset.lat,
      lng: preset.lng,
      city: preset.name,
      isGps: false,
    };
    handleSelectLocation(loc);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 lg:py-12 space-y-6">
      {/* Header */}
      <div className="text-center max-w-2xl mx-auto space-y-2">
        <h1 className="text-2xl sm:text-4xl font-extrabold text-navy-900 dark:text-white tracking-tight">
          {t('centers.title')}
        </h1>
        <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300">
          Find government service centers, Aadhaar Kendras, and e-Sevai kiosks nearest to your town or village.
        </p>
      </div>

      {/* Google-Style Place Search Bar */}
      <div className="p-4 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic space-y-3">
        <div className="space-y-1">
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <Compass className="w-3.5 h-3.5 text-teal" />
              <span>Your Location (GPS or type any city, district, or PIN code)</span>
            </span>
            {activeLocation?.isGps && (
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300">
                GPS Active
              </span>
            )}
          </label>

          {/* Autocomplete Input */}
          <LocationAutocomplete
            currentLocationLabel={activeLocation?.label || ''}
            onSelectLocation={handleSelectLocation}
            onDetectLocation={handleDetectLocation}
            isLocating={isLocating}
          />
        </div>

        {locationRequired && !activeLocation && (
          <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs text-amber-900 dark:text-amber-200">
            Browser geolocation was denied or is unavailable. Enter your <strong>city, district, or PIN code</strong> above or search by keyword below to view verified centers without guessing your city.
          </div>
        )}

        {/* Quick Town Chips */}
        <div className="flex items-center gap-2 overflow-x-auto pt-1 pb-1 scrollbar-none">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider shrink-0 mr-1 flex items-center gap-1">
            <MapPin className="w-3.5 h-3.5 text-teal" />
            <span>Select Town Manually:</span>
          </span>
          {QUICK_TOWNS.map((town) => {
            const isMatch =
              activeLocation !== null &&
              Math.abs(town.lat - activeLocation.lat) < 0.05 &&
              Math.abs(town.lng - activeLocation.lng) < 0.05;

            return (
              <button
                key={town.id}
                type="button"
                onClick={() => handleQuickTown(town)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap transition-all flex items-center gap-1.5 ${
                  isMatch
                    ? 'bg-teal text-white shadow-sm'
                    : 'bg-slate-100 dark:bg-navy-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-navy-700'
                }`}
              >
                <span>{town.name}</span>
                {isMatch && <Check className="w-3 h-3 text-white" />}
              </button>
            );
          })}
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 rounded-2xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-civic flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        {/* Keyword Search */}
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by center name, street, or service offered..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl text-xs sm:text-sm bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-navy-700 text-navy-900 dark:text-white outline-none focus:border-teal"
          />
          {isSearching && (
            <Loader2 className="w-4 h-4 text-teal animate-spin absolute right-3.5 top-1/2 -translate-y-1/2" />
          )}
        </div>

        {/* Radius Filter */}
        <div className="flex items-center gap-1.5 shrink-0">
          <SlidersHorizontal className="w-3.5 h-3.5 text-slate-400 shrink-0 ml-1" />
          <select
            value={selectedRadius}
            onChange={(e) =>
              setSelectedRadius(e.target.value === 'all' ? 'all' : Number(e.target.value))
            }
            className="py-2.5 px-3 rounded-xl border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-950 text-navy-900 dark:text-white text-xs outline-none focus:border-teal font-medium"
          >
            {radiusOptions.map((opt) => (
              <option key={opt.id} value={opt.id}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Type Filter Pills */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none">
        <Filter className="w-3.5 h-3.5 text-slate-400 shrink-0 mr-1" />
        {centerTypes.map((type) => (
          <button
            key={type.id}
            onClick={() => setSelectedType(type.id as CenterType | 'all')}
            className={`px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap transition-all ${
              selectedType === type.id
                ? 'bg-teal text-white shadow-sm'
                : 'bg-white dark:bg-navy-900 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-navy-700 hover:bg-slate-50'
            }`}
          >
            {type.label}
          </button>
        ))}
      </div>

      {/* Main Split Layout: Center List on left, Interactive Map on right */}
      {isInitialLoading ? (
        <LoadingSpinner message="Calculating nearest verified government service centers to your location..." />
      ) : loadError ? (
        <ErrorState
          title="Could Not Load Service Centers"
          message={loadError}
          onRetry={() => fetchCenters(true)}
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 min-h-[600px] items-start">
          {/* Left: Scrollable List of Centers */}
          <div className="lg:col-span-5 space-y-3 max-h-[650px] overflow-y-auto pr-1">
            <div className="flex items-center justify-between px-1">
              <span className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-teal" />
                <span>Found {centers.length} Centers (Nearest First)</span>
              </span>
              {isSearching && (
                <span className="text-[11px] font-semibold text-teal flex items-center gap-1 animate-pulse">
                  Updating...
                </span>
              )}
            </div>

            {centers.length === 0 ? (
              <div className="space-y-3">
                <EmptyState
                  title={
                    locationRequired && !activeLocation && !debouncedQuery.trim()
                      ? 'Location required to find nearby centers'
                      : 'No verified centers found nearby'
                  }
                  message={
                    activeLocation
                      ? `No verified centers match your filters near ${activeLocation.label}. Try expanding the radius to 'All Distances' or searching by city/PIN code.`
                      : 'Share browser location permission or type your city, district, or PIN code above to find verified centers.'
                  }
                  actionLabel={activeLocation ? 'Show All Distances' : 'Retry Browser Location'}
                  onAction={() => {
                    if (activeLocation) {
                      setSearchQuery('');
                      setSelectedType('all');
                      setSelectedRadius('all');
                    } else {
                      void handleDetectLocation();
                    }
                  }}
                />
              </div>
            ) : (
              centers.map((center, index) => {
                const isSelected = selectedCenter?.id === center.id;
                const isNearest = index === 0 && center.distanceKm != null;

                return (
                  <div
                    key={center.id}
                    onClick={() => setSelectedCenter(center)}
                    className={`p-4 rounded-2xl border transition-all cursor-pointer relative ${
                      isSelected
                        ? 'bg-teal-50/70 dark:bg-teal-950/40 border-teal shadow-civic ring-2 ring-teal/40'
                        : isNearest
                        ? 'bg-emerald-50/50 dark:bg-emerald-950/20 border-emerald-300 dark:border-emerald-800 hover:border-emerald-400'
                        : 'bg-white dark:bg-navy-900 border-slate-200 dark:border-navy-700 hover:border-slate-300'
                    }`}
                  >
                    {/* Top Row: Type and Proximity Badge */}
                    <div className="flex items-start justify-between gap-2 mb-2">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-navy-100 dark:bg-navy-800 text-navy-800 dark:text-navy-200">
                          {center.type.toUpperCase()}
                        </span>
                        {isNearest && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase tracking-wider bg-emerald-600 text-white shadow-sm flex items-center gap-1">
                            <Sparkles className="w-2.5 h-2.5" />
                            <span>Nearest to You</span>
                          </span>
                        )}
                      </div>

                      {center.distanceKm != null && (
                        <span
                          className={`text-xs font-black px-2.5 py-0.5 rounded-full border shadow-sm ${
                            isNearest
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800'
                              : 'bg-teal-50 text-teal dark:bg-teal-950 dark:text-teal-300 border-teal-200 dark:border-teal-800'
                          }`}
                        >
                          {center.distanceKm} km away
                        </span>
                      )}
                    </div>

                    <h3 className="text-sm font-bold text-navy-900 dark:text-white mb-1">
                      {center.name}
                    </h3>
                    <p className="text-xs text-slate-600 dark:text-slate-400 mb-3 leading-snug">
                      {center.address}, {center.city}, {center.state} - {center.pincode}
                    </p>

                    <div className="space-y-1 text-xs text-slate-500 dark:text-slate-400 mb-3">
                      <div className="flex items-center gap-1.5">
                        <Clock className="w-3.5 h-3.5 text-teal shrink-0" />
                        <span>
                          {center.openingHours
                            ? `${center.openingHours}${center.workingDays ? ` (${center.workingDays})` : ''}`
                            : 'Operating hours not verified'}
                        </span>
                      </div>
                      {center.phone && (
                        <div className="flex items-center gap-1.5">
                          <Phone className="w-3.5 h-3.5 text-teal shrink-0" />
                          <span>{center.phone}</span>
                        </div>
                      )}
                    </div>

                    <div className="flex flex-wrap gap-1 mb-3">
                      {center.servicesOffered.slice(0, 3).map((srv, idx) => (
                        <span
                          key={idx}
                          className="text-[10px] px-2 py-0.5 rounded-md bg-slate-100 dark:bg-navy-800 text-slate-700 dark:text-slate-300"
                        >
                          {srv}
                        </span>
                      ))}
                      {center.servicesOffered.length > 3 && (
                        <span className="text-[10px] text-slate-400 self-center">
                          +{center.servicesOffered.length - 3} more
                        </span>
                      )}
                    </div>

                    <div className="pt-2 border-t border-slate-100 dark:border-navy-800 flex items-center justify-between">
                      <span className="text-[11px] text-teal font-semibold">
                        {isSelected ? '✓ Selected on Map' : 'Click to view on map'}
                      </span>
                      <a
                        href={`https://www.google.com/maps/dir/?api=1&destination=${center.lat},${center.lng}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="inline-flex items-center gap-1 text-xs font-bold text-navy-900 dark:text-white hover:text-teal transition-colors"
                      >
                        <span>{t('centers.getDirections')}</span>
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Right: Leaflet Interactive Map */}
          <div className="lg:col-span-7 h-[500px] lg:h-[650px] sticky top-24">
            <MapView
              centers={centers}
              selectedCenter={selectedCenter}
              onSelectCenter={(c) => setSelectedCenter(c)}
              userCoords={
                activeLocation ? { lat: activeLocation.lat, lng: activeLocation.lng } : null
              }
              userLocationName={activeLocation?.label}
            />
          </div>
        </div>
      )}
    </div>
  );
};

export default NearbyCentersPage;

import React, { useState, useEffect, useRef } from 'react';
import { MapPin, Search, Navigation, X, Loader2, Compass } from 'lucide-react';
import locationService, { PlaceSuggestion, UserLocation } from '../services/locationService';

interface LocationAutocompleteProps {
  currentLocationLabel: string;
  onSelectLocation: (loc: UserLocation) => void;
  onDetectLocation: () => void;
  isLocating?: boolean;
}

export const LocationAutocomplete: React.FC<LocationAutocompleteProps> = ({
  currentLocationLabel,
  onSelectLocation,
  onDetectLocation,
  isLocating = false,
}) => {
  const [inputValue, setInputValue] = useState(currentLocationLabel);
  const [suggestions, setSuggestions] = useState<PlaceSuggestion[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(-1);

  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Sync input value with prop changes
  useEffect(() => {
    setInputValue(currentLocationLabel);
  }, [currentLocationLabel]);

  // Click outside listener
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Debounced search for place suggestions
  useEffect(() => {
    if (!inputValue || inputValue.trim().length < 2 || inputValue === currentLocationLabel) {
      setSuggestions([]);
      return;
    }

    const timer = setTimeout(async () => {
      setIsLoading(true);
      try {
        const results = await locationService.searchPlaces(inputValue);
        setSuggestions(results);
        setIsOpen(results.length > 0);
        setSelectedIndex(-1);
      } finally {
        setIsLoading(false);
      }
    }, 300);

    return () => clearTimeout(timer);
  }, [inputValue, currentLocationLabel]);

  const handleSelectSuggestion = (item: PlaceSuggestion) => {
    const userLoc: UserLocation = {
      label: item.mainText ? `${item.mainText}, ${item.secondaryText}` : item.displayName,
      lat: item.lat,
      lng: item.lng,
      city: item.mainText,
      isGps: false,
    };
    setInputValue(userLoc.label);
    setIsOpen(false);
    onSelectLocation(userLoc);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!isOpen || suggestions.length === 0) return;

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev < suggestions.length - 1 ? prev + 1 : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev > 0 ? prev - 1 : suggestions.length - 1));
    } else if (e.key === 'Enter' && selectedIndex >= 0) {
      e.preventDefault();
      handleSelectSuggestion(suggestions[selectedIndex]);
    } else if (e.key === 'Escape') {
      setIsOpen(false);
    }
  };

  const handleClear = () => {
    setInputValue('');
    setSuggestions([]);
    inputRef.current?.focus();
  };

  return (
    <div className="relative w-full" ref={containerRef}>
      <div className="relative flex items-center">
        <div className="absolute left-3.5 top-1/2 -translate-y-1/2 text-teal flex items-center pointer-events-none">
          <MapPin className="w-4 h-4 text-teal animate-pulse" />
        </div>

        <input
          ref={inputRef}
          type="text"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onFocus={() => {
            if (suggestions.length > 0) setIsOpen(true);
          }}
          onKeyDown={handleKeyDown}
          placeholder="Search your town, village, locality, or PIN code (e.g. Koothanallur, Mannargudi, 614101)..."
          className="w-full pl-10 pr-24 py-3 rounded-2xl text-xs sm:text-sm bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 shadow-sm text-navy-900 dark:text-white outline-none focus:border-teal focus:ring-2 focus:ring-teal/20 transition-all font-medium"
        />

        <div className="absolute right-2.5 top-1/2 -translate-y-1/2 flex items-center gap-1.5">
          {isLoading && <Loader2 className="w-4 h-4 text-teal animate-spin" />}

          {inputValue && (
            <button
              type="button"
              onClick={handleClear}
              className="p-1 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-navy-800 transition-colors"
              title="Clear input"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}

          <button
            type="button"
            onClick={onDetectLocation}
            disabled={isLocating}
            className="flex items-center gap-1 px-2.5 py-1.5 bg-teal/10 hover:bg-teal/20 dark:bg-teal-900/30 text-teal dark:text-teal-300 font-bold text-xs rounded-xl transition-all active:scale-95"
            title="Auto-detect my current location"
          >
            <Navigation className={`w-3.5 h-3.5 ${isLocating ? 'animate-spin' : ''}`} />
            <span className="hidden sm:inline">Locate</span>
          </button>
        </div>
      </div>

      {/* Floating Suggestions Dropdown */}
      {isOpen && (
        <div className="absolute left-0 right-0 mt-2 bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-2xl shadow-2xl py-2 z-50 max-h-72 overflow-y-auto animate-in fade-in slide-in-from-top-2 duration-150">
          <div className="px-3.5 py-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-400 border-b border-slate-100 dark:border-navy-800 flex items-center justify-between">
            <span>Location Suggestions</span>
            <span className="text-teal font-semibold">Select to find nearest centers</span>
          </div>

          {suggestions.map((item, idx) => (
            <button
              key={item.id}
              type="button"
              onClick={() => handleSelectSuggestion(item)}
              className={`w-full text-left px-3.5 py-2.5 flex items-start gap-3 transition-colors ${
                selectedIndex === idx
                  ? 'bg-teal-50 dark:bg-teal-950/40 text-teal-900 dark:text-teal-200'
                  : 'hover:bg-slate-50 dark:hover:bg-navy-800/60 text-navy-900 dark:text-slate-200'
              }`}
            >
              <div className="w-7 h-7 rounded-lg bg-teal/10 text-teal dark:bg-teal-900/30 flex items-center justify-center shrink-0 mt-0.5">
                <Compass className="w-3.5 h-3.5" />
              </div>

              <div className="flex-1 min-w-0">
                <div className="text-xs sm:text-sm font-bold truncate text-navy-900 dark:text-white">
                  {item.mainText}
                </div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                  {item.secondaryText}
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default LocationAutocomplete;

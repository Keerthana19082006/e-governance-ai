import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Globe, ChevronDown, Check } from 'lucide-react';
import { SupportedLanguage } from '../types';

const LANGUAGES: { code: SupportedLanguage; label: string; native: string }[] = [
  { code: 'en', label: 'English', native: 'English' },
  { code: 'ta', label: 'Tamil', native: 'தமிழ்' },
  { code: 'te', label: 'Telugu', native: 'తెలుగు' },
  { code: 'hi', label: 'Hindi', native: 'हिन्दी' },
];

interface LanguageSelectorProps {
  compact?: boolean;
}

export const LanguageSelector: React.FC<LanguageSelectorProps> = ({ compact = false }) => {
  const { i18n } = useTranslation();
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const currentLang = LANGUAGES.find((l) => l.code === (i18n.language.split('-')[0] as SupportedLanguage)) || LANGUAGES[0];

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const changeLanguage = (code: SupportedLanguage) => {
    i18n.changeLanguage(code);
    localStorage.setItem('egov_language', code);
    setIsOpen(false);
  };

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 px-3 py-1.5 text-xs font-semibold text-navy-800 dark:text-navy-100 bg-white/80 dark:bg-navy-800/80 hover:bg-mint-100 dark:hover:bg-navy-700 border border-slate-200 dark:border-navy-600 rounded-lg shadow-sm transition-all focus:outline-none focus:ring-2 focus:ring-teal"
        aria-label="Select Language"
        aria-expanded={isOpen}
      >
        <Globe className="w-3.5 h-3.5 text-teal" />
        <span className="font-medium">{compact ? currentLang.native : `${currentLang.native} (${currentLang.code.toUpperCase()})`}</span>
        <ChevronDown className="w-3 h-3 text-slate-400" />
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-1.5 w-44 bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl shadow-civic-lg py-1.5 z-50 animate-in fade-in zoom-in-95">
          <div className="px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
            Select Language
          </div>
          {LANGUAGES.map((lang) => (
            <button
              key={lang.code}
              onClick={() => changeLanguage(lang.code)}
              className={`w-full flex items-center justify-between px-3 py-2 text-xs text-left transition-colors ${
                currentLang.code === lang.code
                  ? 'bg-teal-50 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300 font-semibold'
                  : 'text-navy-800 dark:text-navy-200 hover:bg-slate-50 dark:hover:bg-navy-800'
              }`}
            >
              <div>
                <div className="font-medium">{lang.native}</div>
                <div className="text-[10px] text-slate-400">{lang.label}</div>
              </div>
              {currentLang.code === lang.code && <Check className="w-3.5 h-3.5 text-teal" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default LanguageSelector;

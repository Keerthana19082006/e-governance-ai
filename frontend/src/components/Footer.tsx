import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, ExternalLink, Mail, Phone, MapPin, Heart } from 'lucide-react';

export const Footer: React.FC = () => {
  const { t } = useTranslation();

  const officialPortals = [
    { name: 'National Portal of India', url: 'https://www.india.gov.in/' },
    { name: 'UIDAI - Aadhaar Portal', url: 'https://myaadhaar.uidai.gov.in/' },
    { name: 'Income Tax e-Filing / PAN', url: 'https://www.incometax.gov.in/' },
    { name: 'Passport Seva Kendra', url: 'https://www.passportindia.gov.in/' },
    { name: 'ECI Voters Portal', url: 'https://voters.eci.gov.in/' },
    { name: 'Parivahan Sewa (Transport)', url: 'https://parivahan.gov.in/' },
  ];

  return (
    <footer className="bg-navy-950 text-slate-300 border-t border-navy-800 transition-colors duration-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 lg:gap-12">
          {/* Brand & Vision */}
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-navy-800 border border-teal/40 flex items-center justify-center text-teal">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <span className="font-extrabold text-lg text-white tracking-tight">
                e-Governance Assistance
              </span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              {t('footer.tagline')}
            </p>
            <div className="pt-2 text-xs text-slate-400 space-y-1.5">
              <div className="flex items-center gap-2">
                <Mail className="w-3.5 h-3.5 text-teal" />
                <span>support@egov-assistance.gov.in</span>
              </div>
              <div className="flex items-center gap-2">
                <Phone className="w-3.5 h-3.5 text-teal" />
                <span>National Citizen Toll-Free: 1800-11-4000</span>
              </div>
              <div className="flex items-center gap-2">
                <MapPin className="w-3.5 h-3.5 text-teal" />
                <span>New Delhi, India (Pan-India Coverage)</span>
              </div>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-white mb-4">
              {t('footer.quickLinks')}
            </h4>
            <ul className="space-y-2 text-xs">
              <li>
                <Link to="/services" className="hover:text-teal transition-colors">
                  {t('nav.services')}
                </Link>
              </li>
              <li>
                <Link to="/documents" className="hover:text-teal transition-colors">
                  {t('nav.documents')}
                </Link>
              </li>
              <li>
                <Link to="/centers" className="hover:text-teal transition-colors">
                  {t('nav.centers')}
                </Link>
              </li>
              <li>
                <Link to="/chatbot" className="hover:text-teal transition-colors flex items-center gap-1">
                  <span>{t('nav.assistant')}</span>
                  <span className="px-1 py-0.5 text-[9px] bg-teal/20 text-teal-300 rounded font-bold">AI</span>
                </Link>
              </li>
              <li>
                <Link to="/login" className="hover:text-teal transition-colors">
                  {t('nav.login')} / {t('nav.register')}
                </Link>
              </li>
            </ul>
          </div>

          {/* Verified Official Portals */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-white mb-4">
              {t('footer.portals')}
            </h4>
            <ul className="space-y-2 text-xs">
              {officialPortals.map((portal) => (
                <li key={portal.name}>
                  <a
                    href={portal.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="hover:text-teal transition-colors flex items-center justify-between group"
                  >
                    <span>{portal.name}</span>
                    <ExternalLink className="w-3 h-3 opacity-50 group-hover:opacity-100 group-hover:text-teal transition-opacity" />
                  </a>
                </li>
              ))}
            </ul>
          </div>

          {/* Trust Seal & College Project Notice */}
          <div className="space-y-4">
            <h4 className="text-xs font-bold uppercase tracking-wider text-white">
              Civic Trust & Standards
            </h4>
            <div className="p-4 rounded-xl bg-navy-900 border border-navy-800 text-xs text-slate-400 space-y-2">
              <div className="flex items-center gap-2 text-emerald-400 font-semibold">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
                <span>Zero Middleman Guarantee</span>
              </div>
              <p className="text-[11px] leading-relaxed">
                Direct citizen guidance with verified portal endpoints. No third-party processing fee.
              </p>
            </div>
            <div className="text-[10px] text-slate-500">
              Final Year Engineering Demonstration Prototype • Built with React, TypeScript & Vite
            </div>
          </div>
        </div>

        {/* Disclaimer & Copyright */}
        <div className="mt-12 pt-8 border-t border-navy-900 text-xs text-slate-500 space-y-3">
          <p className="leading-relaxed text-[11px]">
            {t('footer.legalDisclaimer')}
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 text-[11px] pt-2">
            <div>© {new Date().getFullYear()} e-Governance Assistance System. {t('footer.rights')}</div>
            <div className="flex items-center gap-1 text-slate-400">
              <span>Engineered with</span>
              <Heart className="w-3.5 h-3.5 text-rose-500 fill-rose-500" />
              <span>for Digital India</span>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;

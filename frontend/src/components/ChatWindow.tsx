import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import {
  Send,
  Trash2,
  Sparkles,
  Bot,
  User,
  AlertCircle,
  ExternalLink,
  ChevronRight,
  Globe,
  MapPin,
  Clock,
  Phone,
  Mail,
  Navigation,
  Search,
} from 'lucide-react';
import { CHAT_SESSION_KEY, getApiErrorMessage } from '../api/client';
import centersService from '../services/centersService';
import chatbotService, { AskQuestionOptions } from '../services/chatbotService';
import locationService, { isValidCoordinates } from '../services/locationService';
import { ChatMessage, ServiceCenter, SuggestedAction, SupportedLanguage } from '../types';

interface ChatWindowProps {
  initialLanguage?: SupportedLanguage;
}

const CENTER_QUERY_PHRASES = [
  'service center',
  'service centre',
  'service centers',
  'service centres',
  'nearby center',
  'nearby centre',
  'nearby centers',
  'nearby centres',
  'nearest center',
  'nearest centre',
  'closest center',
  'closest centre',
  'find nearby',
  'near me',
  'csc',
  'common service',
  'aadhaar seva kendra',
  'aadhaar center',
  'aadhaar centre',
  'passport seva kendra',
  'passport center',
  'passport centre',
  'eseva',
  'esevai',
  'e-seva',
  'e-sevai',
  'meeseva',
  'taluk office',
  'kendra',
  'மையம்',
  'சேவை மையம்',
  'కేంద్రం',
  'సేవా కేంద్రం',
  'सेवा केंद्र',
  'नजदीकी',
];

const GENERIC_LOCATION_TOKENS = new Set([
  'me',
  'here',
  'my',
  'location',
  'gps',
  'nearby',
  'nearest',
  'closest',
  'government',
  'govt',
  'service',
  'services',
  'center',
  'centers',
  'centre',
  'centres',
  'csc',
  'esevai',
  'eseva',
  'meeseva',
  'kendra',
  'office',
  'india',
  'please',
]);

export function isNearbyCenterQuery(text: string): boolean {
  const lower = (text || '').toLowerCase().trim();
  if (!lower) return false;
  if (CENTER_QUERY_PHRASES.some((phrase) => lower.includes(phrase))) {
    return true;
  }
  const hasProximity = ['nearby', 'nearest', 'closest', 'near me', 'near ', 'find ', 'locate '].some((p) =>
    lower.includes(p)
  );
  const hasFacility = ['center', 'centre', 'kendra', 'office', 'kiosk', 'csc'].some((f) =>
    lower.includes(f)
  );
  return hasProximity && hasFacility;
}

function extractInlineLocationHint(text: string): string | undefined {
  const pinMatch = (text || '').match(/\b([1-9]\d{5})\b/);
  if (pinMatch) return pinMatch[1];

  const prepMatch = (text || '').match(
    /\b(?:in|at|near|around|for)\s+([A-Za-z0-9][A-Za-z0-9\s,-]{1,50})/i
  );
  if (prepMatch) {
    const tokens = prepMatch[1]
      .trim()
      .replace(/[.?!,]+$/, '')
      .split(/[\s,]+/)
      .filter((t) => t && !GENERIC_LOCATION_TOKENS.has(t.toLowerCase()));
    if (tokens.length > 0) {
      return tokens.slice(0, 4).join(' ');
    }
  }
  return undefined;
}

function isSafeHref(url: string): boolean {
  const trimmed = (url || '').trim();
  if (!trimmed) return false;
  if (trimmed.startsWith('/')) return !trimmed.startsWith('//');
  try {
    const parsed = new URL(trimmed);
    return parsed.protocol === 'https:' || parsed.protocol === 'http:';
  } catch {
    return false;
  }
}

function splitBareUrlTrailingPunctuation(rawUrl: string): { cleanUrl: string; trailing: string } {
  let cleanUrl = rawUrl;
  let trailing = '';
  while (/[.,;:!?)]$/.test(cleanUrl)) {
    const last = cleanUrl.slice(-1);
    if (last === ')') {
      const openCount = (cleanUrl.match(/\(/g) || []).length;
      const closeCount = (cleanUrl.match(/\)/g) || []).length;
      if (closeCount <= openCount) break;
    }
    trailing = last + trailing;
    cleanUrl = cleanUrl.slice(0, -1);
  }
  return { cleanUrl, trailing };
}

function renderFormattedText(text: string): React.ReactNode {
  // Insert spacing if markdown links were emitted directly adjacent: `)[` -> `) [`
  const normalized = (text || '').replace(/\]\(([^)]+)\)\[/g, ']($1) [');
  const tokenRegex =
    /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|https?:\/\/[^\s<>()]+(?:\([^\s<>()]*\))?[^\s<>]*)/g;
  const segments = normalized.split(tokenRegex).filter((s) => s !== undefined && s !== '');

  return segments.map((segment, i) => {
    if (segment.startsWith('**') && segment.endsWith('**') && segment.length > 4) {
      return (
        <strong key={i} className="font-bold text-navy-900 dark:text-white">
          {segment.slice(2, -2)}
        </strong>
      );
    }
    if (segment.startsWith('*') && segment.endsWith('*') && segment.length > 2) {
      return (
        <em key={i} className="italic">
          {segment.slice(1, -1)}
        </em>
      );
    }
    if (segment.startsWith('`') && segment.endsWith('`') && segment.length > 2) {
      return (
        <code
          key={i}
          className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-navy-900 text-navy-900 dark:text-teal-300 font-mono text-[11px]"
        >
          {segment.slice(1, -1)}
        </code>
      );
    }

    const linkMatch = segment.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (linkMatch) {
      const [, label, rawHref] = linkMatch;
      const href = rawHref.trim();
      const prevSegment = i > 0 ? segments[i - 1] : '';
      const needsSeparator =
        typeof prevSegment === 'string' && /^\[[^\]]+\]\([^)]+\)$/.test(prevSegment);

      if (isSafeHref(href)) {
        return (
          <React.Fragment key={i}>
            {needsSeparator && ' '}
            <a
              href={href}
              target={href.startsWith('http') ? '_blank' : undefined}
              rel={href.startsWith('http') ? 'noopener noreferrer' : undefined}
              className="inline-flex items-center gap-1 text-teal font-semibold underline underline-offset-2 hover:text-teal-600 break-words"
            >
              <span>{label.trim()}</span>
              {href.startsWith('http') && <ExternalLink className="w-3 h-3 shrink-0 inline" />}
            </a>
          </React.Fragment>
        );
      }
      return <span key={i}>{label}</span>;
    }

    if (/^https?:\/\//i.test(segment)) {
      const { cleanUrl, trailing } = splitBareUrlTrailingPunctuation(segment);
      if (isSafeHref(cleanUrl)) {
        return (
          <React.Fragment key={i}>
            <a
              href={cleanUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-teal font-semibold underline underline-offset-2 hover:text-teal-600 break-all"
            >
              <span>{cleanUrl}</span>
              <ExternalLink className="w-3 h-3 shrink-0 inline" />
            </a>
            {trailing}
          </React.Fragment>
        );
      }
    }

    return <React.Fragment key={i}>{segment}</React.Fragment>;
  });
}

const MarkdownContent: React.FC<{ content: string }> = ({ content }) => {
  const lines = content.split(/\r?\n/);

  return (
    <div className="space-y-2 text-xs sm:text-sm leading-relaxed break-words">
      {lines.map((line, idx) => {
        const trimmed = line.trim();

        const headingMatch = trimmed.match(/^(#{1,4})\s+(.*)$/);
        if (headingMatch) {
          return (
            <h4
              key={idx}
              className="font-extrabold text-sm sm:text-base text-navy-900 dark:text-white mt-2 mb-1"
            >
              {renderFormattedText(headingMatch[2])}
            </h4>
          );
        }

        if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
          const itemText = trimmed.substring(2);
          return (
            <div key={idx} className="flex items-start gap-2 pl-2">
              <span className="w-1.5 h-1.5 rounded-full bg-teal shrink-0 mt-1.5" />
              <div className="min-w-0 flex-1">{renderFormattedText(itemText)}</div>
            </div>
          );
        }

        if (/^\d+\.\s/.test(trimmed)) {
          return (
            <div key={idx} className="flex items-start gap-2 pl-2">
              <span className="font-bold text-teal shrink-0">{trimmed.match(/^\d+\./)?.[0]}</span>
              <div className="min-w-0 flex-1">
                {renderFormattedText(trimmed.replace(/^\d+\.\s/, ''))}
              </div>
            </div>
          );
        }

        if (!trimmed) {
          return <div key={idx} className="h-1" />;
        }

        return <p key={idx}>{renderFormattedText(trimmed)}</p>;
      })}
    </div>
  );
};

export const ChatWindow: React.FC<ChatWindowProps> = ({ initialLanguage = 'en' }) => {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();

  const [selectedLang, setSelectedLang] = useState<SupportedLanguage>(
    (i18n.language.split('-')[0] as SupportedLanguage) || initialLanguage
  );
  const [conversationId, setConversationId] = useState<string | null>(null);

  const initialWelcomeText: Record<SupportedLanguage, string> = {
    en: 'Namaste! I am your AI Citizen Guidance Assistant. How can I help you today with government documents, eligibility, or services?',
    ta: 'வணக்கம்! நான் உங்கள் அரசு சேவைகள் AI வழிகாட்டி. பான் கார்டு, ஆதார், பாஸ்போர்ட் மற்றும் சான்றிதழ்கள் குறித்து என்ன உதவி வேண்டும்?',
    te: 'నమస్కారం! నేను మీ పౌర AI సహాయకుడిని. పాన్ కార్డ్, ఆధార్, పాస్‌పోర్ట్ లేదా ఇతర ప్రభుత్వ సేవల గురించి ఎలా సహాయపడగలను?',
    hi: 'नमस्ते! मैं आपका नागरिक ई-गवर्नेंस एआई सहायक हूँ। आज मैं सरकारी दस्तावेजों, पात्रता अथवा सेवाओं में आपकी क्या सहायता कर सकता हूँ?',
  };

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'msg-welcome',
      sender: 'assistant',
      text: initialWelcomeText[selectedLang] || initialWelcomeText.en,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);

  const [inputText, setInputText] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [manualLocationInput, setManualLocationInput] = useState('');
  const [lastCenterQuery, setLastCenterQuery] = useState<string>('Find nearby government service centers');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const suggestedQuestions: Record<SupportedLanguage, string[]> = {
    en: [
      'What documents are needed for PAN Card?',
      'How can I update my Aadhaar address?',
      'Where can I apply for Voter ID?',
      'Find nearby government service centers.',
      'What is the fee for an Indian Passport?',
    ],
    ta: [
      'பான் கார்டுக்கு என்ன ஆவணங்கள் தேவை?',
      'ஆதார் முகவரியை எவ்வாறு மாற்றுவது?',
      'வாக்காளர் அடையாள அட்டைக்கு எங்கு விண்ணப்பிப்பது?',
      'அருகிலுள்ள அரசு சேவை மையங்கள்.',
    ],
    te: [
      'పాన్ కార్డ్ కోసం అవసరమైన పత్రాలు ఏమిటి?',
      'ఆధార్ చిరునామాను ఎలా మార్చాలి?',
      'ఓటరు గుర్తింపు కార్డు కోసం ఎక్కడ దరఖాస్తు చేయాలి?',
    ],
    hi: [
      'पैन कार्ड हेतु क्या दस्तावेज़ आवश्यक हैं?',
      'आधार कार्ड में पता कैसे सुधारें?',
      'मतदाता पहचान पत्र के लिए कहां आवेदन करें?',
      'नजदीकी सरकारी सेवा केंद्र खोजें।',
    ],
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  const appendAssistantMessage = (msg: Omit<ChatMessage, 'id' | 'sender' | 'timestamp'>) => {
    setMessages((prev) => [
      ...prev,
      {
        id: `asst-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        sender: 'assistant',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        ...msg,
      },
    ]);
  };

  const handleSend = async (
    questionToSend?: string,
    overrideOptions?: AskQuestionOptions
  ) => {
    const text = (questionToSend || inputText).trim();
    if (!text || isThinking) return;

    const userMsg: ChatMessage = {
      id: `usr-${Date.now()}`,
      sender: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!questionToSend) setInputText('');
    setIsThinking(true);
    setStatusMessage(null);

    let askOptions: AskQuestionOptions | undefined = overrideOptions;
    const asksForCenters = isNearbyCenterQuery(text);
    const inlinePlace = asksForCenters ? extractInlineLocationHint(text) : undefined;

    if (asksForCenters) {
      setLastCenterQuery(text);
    }

    try {
      if (
        asksForCenters &&
        !overrideOptions?.locationQuery &&
        typeof overrideOptions?.latitude !== 'number' &&
        !inlinePlace
      ) {
        setStatusMessage('Requesting your browser location permission to find nearest verified centers...');
        const geo = await locationService.requestBrowserGeolocation();
        if (geo.status === 'granted' && geo.coords && isValidCoordinates(geo.coords.lat, geo.coords.lng)) {
          askOptions = {
            latitude: geo.coords.lat,
            longitude: geo.coords.lng,
            radiusKm: 50,
          };
          setStatusMessage('Searching verified centers closest to your GPS coordinates...');
        } else {
          appendAssistantMessage({
            text:
              geo.errorMessage ||
              'Location permission is required to automatically rank centers by distance. Enter your **city, district, or 6-digit PIN code** below to find verified centers near you.',
            locationStatus: 'location_required',
            requiresManualLocation: true,
            suggestedActions: [{ label: 'Open Interactive Centers Map', action: '/centers' }],
          });
          return;
        }
      } else if (asksForCenters && !overrideOptions && inlinePlace) {
        askOptions = { locationQuery: inlinePlace };
      }

      const response = await chatbotService.askQuestion(
        text,
        selectedLang,
        conversationId,
        askOptions
      );
      if (response.conversationId) {
        setConversationId(response.conversationId);
      }

      const needsManualFallback =
        response.locationStatus === 'location_required' ||
        response.locationStatus === 'coordinates_no_nearby' ||
        response.locationStatus === 'manual_query_no_match';

      appendAssistantMessage({
        text: response.answer,
        suggestedActions: response.suggestedActions,
        sources: response.sources,
        nearbyCenters: response.nearbyCenters,
        locationStatus: response.locationStatus,
        requiresManualLocation: needsManualFallback,
      });
    } catch (err) {
      // If AI service returned an error during a coordinate/location lookup, recover ONLY real DB centers if coordinates/place exist
      if (
        asksForCenters &&
        askOptions &&
        (typeof askOptions.latitude === 'number' || askOptions.locationQuery)
      ) {
        try {
          const fallbackCenters =
            typeof askOptions.latitude === 'number' && typeof askOptions.longitude === 'number'
              ? await centersService.filterCenters(
                  '',
                  'all',
                  { lat: askOptions.latitude, lng: askOptions.longitude },
                  askOptions.radiusKm ?? 50
                )
              : await centersService.filterCenters(askOptions.locationQuery || '', 'all');

          if (fallbackCenters.length > 0) {
            appendAssistantMessage({
              text: '### Verified Nearest Service Centers\n\nRetrieved verified centers directly from the government service center registry:',
              nearbyCenters: fallbackCenters.slice(0, 6),
              locationStatus:
                typeof askOptions.latitude === 'number'
                  ? 'coordinates_matched'
                  : 'manual_query_matched',
              suggestedActions: [{ label: 'Open Interactive Centers Map', action: '/centers' }],
            });
            return;
          }
        } catch {
          // Fall through to real error display
        }
      }

      appendAssistantMessage({
        text: getApiErrorMessage(
          err,
          'Unable to reach the Civic AI backend service. Please verify the API server is running and try again.'
        ),
        isError: true,
      });
    } finally {
      setIsThinking(false);
      setStatusMessage(null);
    }
  };

  const handleManualLocationSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const loc = manualLocationInput.trim();
    if (!loc || isThinking) return;
    setManualLocationInput('');
    await handleSend(`Find government service centers near ${loc}`, { locationQuery: loc });
  };

  const handleRetryGeolocation = async () => {
    if (isThinking) return;
    await handleSend(lastCenterQuery);
  };

  const handleClear = async () => {
    const activeConvId = conversationId;
    setConversationId(null);
    setMessages([
      {
        id: `msg-${Date.now()}`,
        sender: 'assistant',
        text: initialWelcomeText[selectedLang],
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
    if (activeConvId) {
      await chatbotService.deleteConversation(activeConvId).catch(() => undefined);
    }
    sessionStorage.removeItem(CHAT_SESSION_KEY);
  };

  const handleActionClick = (action: SuggestedAction) => {
    if (action.action && action.action.startsWith('/')) {
      navigate(action.action);
    } else if (action.link && isSafeHref(action.link)) {
      window.open(action.link, '_blank', 'noopener,noreferrer');
    }
  };

  const renderCenterCards = (centers: ServiceCenter[]) => (
    <div className="mt-4 pt-3 border-t border-slate-100 dark:border-navy-700/80 space-y-2.5">
      <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-teal">
        <MapPin className="w-3.5 h-3.5" />
        <span>Verified Nearby Service Centers ({centers.length})</span>
      </div>
      <div className="space-y-2.5">
        {centers.map((center) => (
          <div
            key={center.id}
            className="p-3.5 rounded-xl bg-slate-50 dark:bg-navy-900/80 border border-slate-200 dark:border-navy-700 space-y-2"
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="space-y-0.5 min-w-0">
                <div className="flex items-center gap-1.5 flex-wrap">
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-navy-100 dark:bg-navy-800 text-navy-900 dark:text-slate-200">
                    {center.type.toUpperCase()}
                  </span>
                  <h5 className="font-bold text-xs sm:text-sm text-navy-900 dark:text-white">
                    {center.name}
                  </h5>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300">
                  {center.address}, {center.city}, {center.state} - {center.pincode}
                </p>
              </div>
              {center.distanceKm != null && (
                <span className="shrink-0 text-xs font-extrabold px-2.5 py-1 rounded-full bg-emerald-100 dark:bg-emerald-950/70 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                  {center.distanceKm} km away
                </span>
              )}
            </div>

            <div className="flex flex-col gap-1 text-[11px] text-slate-600 dark:text-slate-300">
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
              {center.email && (
                <div className="flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-teal shrink-0" />
                  <span>{center.email}</span>
                </div>
              )}
            </div>

            {center.servicesOffered && center.servicesOffered.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-0.5">
                {center.servicesOffered.map((srv, sIdx) => (
                  <span
                    key={sIdx}
                    className="text-[10px] px-2 py-0.5 rounded-md bg-white dark:bg-navy-800 border border-slate-200 dark:border-navy-700 text-slate-700 dark:text-slate-300"
                  >
                    {srv}
                  </span>
                ))}
              </div>
            )}

            <div className="pt-1 flex justify-end">
              <a
                href={`https://www.google.com/maps/dir/?api=1&destination=${center.lat},${center.lng}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs font-bold text-teal hover:text-teal-600"
              >
                <span>Open Directions</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  const renderActionCards = (actions: SuggestedAction[]) => (
    <div className="mt-4 pt-3 border-t border-slate-100 dark:border-navy-700/80 space-y-2">
      <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
        Related Government Services &amp; Actions
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2" role="list">
        {actions.map((action, aIdx) => {
          const isExternal = Boolean(action.link && isSafeHref(action.link));
          const cardClasses =
            'w-full flex items-center justify-between gap-2.5 p-2.5 text-left rounded-xl bg-teal-50/80 dark:bg-teal-950/40 hover:bg-teal text-teal-800 dark:text-teal-200 hover:text-white border border-teal-200 dark:border-teal-800 transition-all group';

          if (isExternal && action.link) {
            return (
              <div key={aIdx} role="listitem">
                <a
                  href={action.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={cardClasses}
                >
                  <div className="min-w-0">
                    <div className="text-xs font-bold leading-snug break-words">{action.label}</div>
                    <div className="text-[10px] opacity-80">Official External Portal</div>
                  </div>
                  <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                </a>
              </div>
            );
          }

          return (
            <div key={aIdx} role="listitem">
              <button
                type="button"
                onClick={() => handleActionClick(action)}
                className={cardClasses}
              >
                <div className="min-w-0">
                  <div className="text-xs font-bold leading-snug break-words">{action.label}</div>
                  <div className="text-[10px] opacity-80">Verified Civic Portal Route</div>
                </div>
                <ChevronRight className="w-3.5 h-3.5 shrink-0" />
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );

  return (
    <div className="flex flex-col h-[700px] max-w-4xl mx-auto bg-white dark:bg-navy-900 rounded-3xl border border-slate-200 dark:border-navy-700 shadow-civic-lg overflow-hidden">
      {/* Top Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 px-6 py-4 bg-gradient-to-r from-navy-900 via-navy-800 to-navy-950 text-white border-b border-navy-700">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-teal text-white flex items-center justify-center shadow-md relative">
            <Bot className="w-6 h-6" />
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 absolute -top-0.5 -right-0.5 ring-2 ring-navy-900" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-extrabold text-sm sm:text-base tracking-tight">
                {t('chatbot.title')}
              </h3>
              <span className="px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider bg-gold text-navy-950 rounded-md">
                Verified AI
              </span>
            </div>
            <p className="text-[11px] text-slate-300">{t('chatbot.subtitle')}</p>
          </div>
        </div>

        {/* Language and Clear */}
        <div className="flex items-center gap-2">
          <div className="flex items-center bg-navy-800/80 rounded-xl border border-navy-700 p-1">
            <Globe className="w-3.5 h-3.5 text-teal ml-1.5 mr-1" />
            {(['en', 'ta', 'te', 'hi'] as SupportedLanguage[]).map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => setSelectedLang(code)}
                className={`px-2 py-1 text-[11px] font-bold rounded-lg uppercase transition-all ${
                  selectedLang === code
                    ? 'bg-teal text-white shadow-sm'
                    : 'text-slate-300 hover:text-white'
                }`}
              >
                {code}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={handleClear}
            className="p-2 text-slate-300 hover:text-rose-400 bg-navy-800/80 hover:bg-navy-800 border border-navy-700 rounded-xl transition-all"
            title={t('chatbot.clearChat')}
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 p-4 sm:p-6 overflow-y-auto space-y-4 bg-slate-50/50 dark:bg-navy-950/40">
        {messages.map((msg) => {
          const isUser = msg.sender === 'user';
          return (
            <div
              key={msg.id}
              className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}
            >
              <div
                className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                  isUser ? 'bg-navy-900 text-white' : 'bg-teal text-white shadow-sm'
                }`}
              >
                {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              <div
                className={`max-w-[88%] sm:max-w-[78%] rounded-2xl p-4 shadow-sm ${
                  isUser
                    ? 'bg-navy-900 text-white rounded-tr-none'
                    : msg.isError
                    ? 'bg-rose-50 dark:bg-rose-950/40 border border-rose-300 dark:border-rose-800 text-rose-900 dark:text-rose-200 rounded-tl-none'
                    : 'bg-white dark:bg-navy-800 border border-slate-200 dark:border-navy-700 text-slate-800 dark:text-slate-200 rounded-tl-none'
                }`}
              >
                <MarkdownContent content={msg.text} />

                {msg.nearbyCenters && msg.nearbyCenters.length > 0 && renderCenterCards(msg.nearbyCenters)}

                {msg.requiresManualLocation && (
                  <div className="mt-4 pt-3 border-t border-slate-100 dark:border-navy-700/80 space-y-2.5">
                    <form onSubmit={handleManualLocationSearch} className="flex flex-col sm:flex-row gap-2">
                      <input
                        type="text"
                        value={manualLocationInput}
                        onChange={(e) => setManualLocationInput(e.target.value)}
                        placeholder="Enter city, district, or 6-digit PIN code (e.g. Chennai, 600017)"
                        aria-label="Manual city, district, or PIN code"
                        className="flex-1 px-3 py-2 rounded-xl text-xs bg-slate-50 dark:bg-navy-900 border border-slate-200 dark:border-navy-700 text-navy-900 dark:text-white outline-none focus:border-teal"
                      />
                      <button
                        type="submit"
                        disabled={!manualLocationInput.trim() || isThinking}
                        className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal hover:bg-teal-600 disabled:opacity-50 text-white text-xs font-bold transition-all shrink-0"
                      >
                        <Search className="w-3.5 h-3.5" />
                        <span>Search Location</span>
                      </button>
                    </form>
                    <button
                      type="button"
                      onClick={handleRetryGeolocation}
                      disabled={isThinking}
                      className="inline-flex items-center gap-1.5 text-xs font-bold text-teal hover:text-teal-600"
                    >
                      <Navigation className="w-3.5 h-3.5" />
                      <span>Use My Browser Location Instead</span>
                    </button>
                  </div>
                )}

                {msg.suggestedActions &&
                  msg.suggestedActions.length > 0 &&
                  renderActionCards(msg.suggestedActions)}

                <div
                  className={`mt-2 text-[10px] text-right ${
                    isUser ? 'text-slate-300' : 'text-slate-400'
                  }`}
                >
                  {msg.timestamp}
                </div>
              </div>
            </div>
          );
        })}

        {isThinking && (
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-xl bg-teal text-white flex items-center justify-center shrink-0 animate-pulse">
              <Bot className="w-4 h-4" />
            </div>
            <div className="bg-white dark:bg-navy-800 border border-slate-200 dark:border-navy-700 rounded-2xl rounded-tl-none p-4 shadow-sm flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-teal animate-spin" />
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                {statusMessage || t('chatbot.thinking')}
              </span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Questions Pills */}
      <div className="p-3 bg-white dark:bg-navy-900 border-t border-slate-200 dark:border-navy-700 overflow-x-auto">
        <div className="flex items-center gap-1.5 text-[11px] text-slate-400 font-bold mb-1.5 px-1">
          <Sparkles className="w-3 h-3 text-gold" />
          <span>{t('chatbot.suggestedTitle')}</span>
        </div>
        <div className="flex items-center gap-2 pb-1">
          {(suggestedQuestions[selectedLang] || suggestedQuestions.en).map((q, i) => (
            <button
              key={i}
              type="button"
              onClick={() => handleSend(q)}
              className="text-xs font-medium px-3 py-1.5 rounded-full bg-slate-100 dark:bg-navy-800 text-slate-700 dark:text-slate-300 hover:bg-teal-50 hover:text-teal dark:hover:bg-teal-950/60 dark:hover:text-teal-300 border border-slate-200 dark:border-navy-700 whitespace-nowrap transition-all"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Input Box Bar */}
      <div className="p-4 bg-white dark:bg-navy-900 border-t border-slate-200 dark:border-navy-700">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder={t('chatbot.inputPlaceholder')}
            className="flex-1 py-3 px-4 rounded-xl text-xs sm:text-sm bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-navy-700 text-navy-900 dark:text-white outline-none focus:border-teal focus:ring-1 focus:ring-teal"
            disabled={isThinking}
          />
          <button
            type="submit"
            disabled={!inputText.trim() || isThinking}
            className="p-3 bg-teal hover:bg-teal-600 disabled:opacity-40 disabled:hover:bg-teal text-white rounded-xl shadow-sm transition-all active:scale-95 shrink-0"
            aria-label="Send query"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>

        <div className="mt-2 flex items-center justify-center gap-1.5 text-[10px] text-slate-400 text-center">
          <AlertCircle className="w-3 h-3 text-slate-400" />
          <span>{t('chatbot.disclaimer')}</span>
        </div>
      </div>
    </div>
  );
};

export default ChatWindow;

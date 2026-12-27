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
} from 'lucide-react';
import { CHAT_SESSION_KEY, getApiErrorMessage } from '../api/client';
import chatbotService from '../services/chatbotService';
import { ChatMessage, SuggestedAction, SupportedLanguage } from '../types';

interface ChatWindowProps {
  initialLanguage?: SupportedLanguage;
}

function isSafeHref(url: string): boolean {
  if (url.startsWith('/')) return true;
  try {
    const parsed = new URL(url);
    return parsed.protocol === 'https:' || parsed.protocol === 'http:';
  } catch {
    return false;
  }
}

function renderFormattedText(text: string): React.ReactNode {
  const tokenRegex = /(\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)]+\))/g;
  const segments = text.split(tokenRegex);

  return segments.map((segment, i) => {
    if (segment.startsWith('**') && segment.endsWith('**')) {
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
    const linkMatch = segment.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (linkMatch) {
      const [, label, href] = linkMatch;
      if (isSafeHref(href)) {
        return (
          <a
            key={i}
            href={href}
            target={href.startsWith('http') ? '_blank' : undefined}
            rel={href.startsWith('http') ? 'noopener noreferrer' : undefined}
            className="text-teal font-semibold underline hover:text-teal-600"
          >
            {label}
          </a>
        );
      }
      return label;
    }
    return segment;
  });
}

const MarkdownContent: React.FC<{ content: string }> = ({ content }) => {
  const lines = content.split('\n');

  return (
    <div className="space-y-2 text-xs sm:text-sm leading-relaxed">
      {lines.map((line, idx) => {
        const trimmed = line.trim();

        if (trimmed.startsWith('### ')) {
          return (
            <h4
              key={idx}
              className="font-extrabold text-sm sm:text-base text-navy-900 dark:text-white mt-2 mb-1"
            >
              {trimmed.replace('### ', '')}
            </h4>
          );
        }

        if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
          const itemText = trimmed.substring(2);
          return (
            <div key={idx} className="flex items-start gap-2 pl-2">
              <span className="w-1.5 h-1.5 rounded-full bg-teal shrink-0 mt-1.5" />
              <span>{renderFormattedText(itemText)}</span>
            </div>
          );
        }

        if (/^\d+\.\s/.test(trimmed)) {
          return (
            <div key={idx} className="flex items-start gap-2 pl-2">
              <span className="font-bold text-teal shrink-0">{trimmed.match(/^\d+\./)?.[0]}</span>
              <span>{renderFormattedText(trimmed.replace(/^\d+\.\s/, ''))}</span>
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

  const handleSend = async (questionToSend?: string) => {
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

    try {
      const response = await chatbotService.askQuestion(text, selectedLang, conversationId);
      if (response.conversationId) {
        setConversationId(response.conversationId);
      }

      const assistantMsg: ChatMessage = {
        id: `asst-${Date.now()}`,
        sender: 'assistant',
        text: response.answer,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        suggestedActions: response.suggestedActions,
        sources: response.sources,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      const errorMsg: ChatMessage = {
        id: `err-${Date.now()}`,
        sender: 'assistant',
        text: getApiErrorMessage(
          err,
          'Unable to reach the Civic AI backend service. Please verify the API server is running and try again.'
        ),
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        isError: true,
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsThinking(false);
    }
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
                className={`max-w-[85%] sm:max-w-[75%] rounded-2xl p-4 shadow-sm ${
                  isUser
                    ? 'bg-navy-900 text-white rounded-tr-none'
                    : msg.isError
                    ? 'bg-rose-50 dark:bg-rose-950/40 border border-rose-300 dark:border-rose-800 text-rose-900 dark:text-rose-200 rounded-tl-none'
                    : 'bg-white dark:bg-navy-800 border border-slate-200 dark:border-navy-700 text-slate-800 dark:text-slate-200 rounded-tl-none'
                }`}
              >
                <MarkdownContent content={msg.text} />

                {msg.suggestedActions && msg.suggestedActions.length > 0 && (
                  <div className="mt-4 pt-3 border-t border-slate-100 dark:border-navy-700/80 flex flex-wrap gap-2">
                    {msg.suggestedActions.map((action, aIdx) => (
                      <button
                        key={aIdx}
                        onClick={() => handleActionClick(action)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold rounded-lg bg-teal-50 dark:bg-teal-950/50 hover:bg-teal text-teal-700 dark:text-teal-300 hover:text-white border border-teal-200 dark:border-teal-800 transition-all active:scale-95"
                      >
                        <span>{action.label}</span>
                        {action.link ? (
                          <ExternalLink className="w-3 h-3" />
                        ) : (
                          <ChevronRight className="w-3 h-3" />
                        )}
                      </button>
                    ))}
                  </div>
                )}

                <div
                  className={`mt-1.5 text-[10px] text-right ${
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
                {t('chatbot.thinking')}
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

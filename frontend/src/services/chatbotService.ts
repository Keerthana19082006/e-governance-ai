import apiClient, { AI_CHAT_TIMEOUT_MS, CHAT_SESSION_KEY } from '../api/client';
import {
  ChatLocationStatus,
  ServiceCenter,
  SuggestedAction,
  SupportedLanguage,
} from '../types';

export interface AskQuestionOptions {
  latitude?: number;
  longitude?: number;
  radiusKm?: number;
  locationQuery?: string;
}

export interface ChatResponse {
  answer: string;
  language: SupportedLanguage;
  source?: string;
  sources?: Array<{ title?: string; url?: string; portal?: string }>;
  disclaimer?: string;
  conversationId: string;
  sessionId?: string | null;
  suggestedActions?: SuggestedAction[];
  nearbyCenters?: ServiceCenter[];
  locationStatus?: ChatLocationStatus | null;
  providerUsed?: string | null;
  keySlotUsed?: string | null;
  modelUsed?: string | null;
  fallbackUsed?: boolean;
}

export interface ChatConversationDetail {
  id: string;
  language: SupportedLanguage;
  createdAt: string;
  updatedAt: string;
  messages: Array<{
    id: string;
    sender: 'user' | 'assistant';
    content: string;
    language: SupportedLanguage;
    sources: Array<{ title?: string; url?: string; portal?: string }>;
    suggestedActions: SuggestedAction[];
    disclaimer?: string | null;
    createdAt: string;
  }>;
}

export const chatbotService = {
  async askQuestion(
    question: string,
    language: SupportedLanguage = 'en',
    conversationId?: string | null,
    options?: AskQuestionOptions
  ): Promise<ChatResponse> {
    const storedSessionId = sessionStorage.getItem(CHAT_SESSION_KEY) || undefined;
        const payload: Record<string, unknown> = {
      query: question,
      language,
      conversationId: conversationId || undefined,
      sessionId: storedSessionId,
    };

    if (
      options &&
      typeof options.latitude === 'number' &&
      typeof options.longitude === 'number'
    ) {
      payload.latitude = options.latitude;
      payload.longitude = options.longitude;
      if (options.radiusKm !== undefined) {
        payload.radiusKm = options.radiusKm;
      }
    }
if (options?.locationQuery && options.locationQuery.trim()) {
  payload.locationQuery = options.locationQuery.trim();
}

const res = await apiClient.post<ChatResponse>('/chatbot/query', payload, {
  timeout: AI_CHAT_TIMEOUT_MS,
  headers: storedSessionId ? { 'X-Chat-Session': storedSessionId } : undefined,
});

if (res.data.sessionId) {
  sessionStorage.setItem(CHAT_SESSION_KEY, res.data.sessionId);
}
return res.data;
  },

  async listConversations(): Promise < ChatConversationDetail[] > {
  const res = await apiClient.get<ChatConversationDetail[]>('/chatbot/conversations');
  return res.data;
},

  async getConversation(conversationId: string): Promise < ChatConversationDetail > {
    const storedSessionId = sessionStorage.getItem(CHAT_SESSION_KEY) || undefined;
    const res = await apiClient.get<ChatConversationDetail>(
      `/chatbot/conversations/${encodeURIComponent(conversationId)}`,
      {
        headers: storedSessionId ? { 'X-Chat-Session': storedSessionId } : undefined,
      }
    );
    return res.data;
  },

    async deleteConversation(conversationId: string): Promise < void> {
      const storedSessionId = sessionStorage.getItem(CHAT_SESSION_KEY) || undefined;
      await apiClient.delete(`/chatbot/conversations/${encodeURIComponent(conversationId)}`, {
        headers: storedSessionId ? { 'X-Chat-Session': storedSessionId } : undefined,
      });
    },
};

export default chatbotService;

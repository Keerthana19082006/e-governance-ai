import { AxiosError, AxiosHeaders } from 'axios';
import { describe, expect, it, vi } from 'vitest';
import apiClient, {
  AI_CHAT_TIMEOUT_MS,
  API_BASE_URL,
  DEFAULT_API_TIMEOUT_MS,
  getApiErrorMessage,
} from '../api/client';
import chatbotService from '../services/chatbotService';

function makeAxiosError(
  status?: number,
  data?: Record<string, unknown>,
  code?: string
): AxiosError {
  const headers = new AxiosHeaders();
  const config = { headers };
  const error = new AxiosError(
    status ? `Request failed with status code ${status}` : 'Network Error',
    code,
    config,
    {},
    status !== undefined
      ? {
          status,
          statusText: 'Error',
          headers,
          config,
          data,
        }
      : undefined
  );
  return error;
}

describe('API client connectivity and error differentiation', () => {
  it('targets IPv4 127.0.0.1 backend API base URL', () => {
    expect(API_BASE_URL).toBe('http://127.0.0.1:8000/api');
  });

  it('distinguishes network unreachable and timeout errors from HTTP responses', () => {
    const netErr = makeAxiosError(undefined, undefined, 'ERR_NETWORK');
    expect(getApiErrorMessage(netErr)).toBe(
      'Unable to reach the server. Please check your connection.'
    );

    const timeoutErr = makeAxiosError(undefined, undefined, 'ECONNABORTED');
    expect(getApiErrorMessage(timeoutErr)).toBe(
      'Request timed out. Please verify the backend server is running.'
    );
  });

  it('distinguishes 401, 403, 422, and 500 server responses safely', () => {
    expect(
      getApiErrorMessage(makeAxiosError(401, { detail: 'Could not validate credentials.' }))
    ).toBe('Could not validate credentials.');
    expect(getApiErrorMessage(makeAxiosError(401, {}))).toContain('session expired');

    expect(getApiErrorMessage(makeAxiosError(403, {}))).toContain('Access denied');

    expect(
      getApiErrorMessage(
        makeAxiosError(422, { detail: [{ msg: 'Field required' }] })
      )
    ).toBe('Field required');
    expect(getApiErrorMessage(makeAxiosError(422, {}))).toContain('failed validation');

    expect(
      getApiErrorMessage(
        makeAxiosError(503, {
          detail:
            'AI assistance providers (Gemini Key 1, Gemini Key 2, Grok) are temporarily unavailable.',
          requestId: 'ai503ref1',
        })
      )
    ).toBe(
      'AI assistance providers (Gemini Key 1, Gemini Key 2, Grok) are temporarily unavailable. (Ref: ai503ref1)'
    );

    expect(
      getApiErrorMessage(
        makeAxiosError(500, {
          detail: 'An internal server error occurred.',
          requestId: 'req1234abcd',
        })
      )
    ).toBe('An internal server error occurred. (Ref: req1234abcd)');

    expect(getApiErrorMessage(makeAxiosError(500, {}))).toBe(
      'An internal server error occurred.'
    );
  });

  it('aligns chatbot request timeout cleanly above backend bounded deadline', async () => {
    expect(DEFAULT_API_TIMEOUT_MS).toBe(30000);
    expect(AI_CHAT_TIMEOUT_MS).toBe(30000);
    expect(AI_CHAT_TIMEOUT_MS).toBeGreaterThanOrEqual(25000);

    const postSpy = vi.spyOn(apiClient, 'post').mockResolvedValueOnce({
      data: {
        answer: 'Verified PAN steps',
        language: 'en',
        conversationId: 'conv-1',
      },
    });

    await chatbotService.askQuestion('PAN documents?', 'en');

    expect(postSpy).toHaveBeenCalledWith(
      '/chatbot/query',
      expect.objectContaining({ query: 'PAN documents?', language: 'en' }),
      expect.objectContaining({ timeout: AI_CHAT_TIMEOUT_MS })
    );
  });
});


import { describe, expect, it, vi } from 'vitest';
import apiClient from '../api/client';
import adminService from '../services/adminService';
import centersService from '../services/centersService';
import chatbotService from '../services/chatbotService';
import documentsService from '../services/documentsService';
import servicesService from '../services/servicesService';

describe('API services propagate errors with zero mock fallback', () => {
  it('servicesService rejects on server failure', async () => {
    vi.spyOn(apiClient, 'get').mockRejectedValueOnce(new Error('500 Internal Server Error'));
    await expect(servicesService.getAllServices()).rejects.toThrow('500 Internal Server Error');

    vi.spyOn(apiClient, 'post').mockRejectedValueOnce(new Error('403 Forbidden'));
    await expect(
      servicesService.createService({
        title: 'Test',
        code: 'T1',
        category: 'identity',
        shortDescription: 'short',
        fullDescription: 'full',
        eligibility: [],
        requiredDocuments: [],
        processingTime: '5d',
        fee: 'Free',
        officialPortalUrl: 'https://india.gov.in',
        officialPortalName: 'India.gov',
      })
    ).rejects.toThrow('403 Forbidden');
  });

  it('centersService rejects on read/write/delete failure', async () => {
    vi.spyOn(apiClient, 'get').mockRejectedValueOnce(new Error('Network down'));
    await expect(centersService.getAllCenters()).rejects.toThrow('Network down');

    vi.spyOn(apiClient, 'delete').mockRejectedValueOnce(new Error('401 Unauthorized'));
    await expect(centersService.deleteCenter('cnt-1')).rejects.toThrow('401 Unauthorized');
  });

  it('documentsService rejects on server failure', async () => {
    vi.spyOn(apiClient, 'get').mockRejectedValueOnce(new Error('503 Unavailable'));
    await expect(documentsService.getDocumentsForService('pan-card')).rejects.toThrow(
      '503 Unavailable'
    );
  });

  it('adminService rejects on server failure instead of returning fabricated stats', async () => {
    vi.spyOn(apiClient, 'get').mockRejectedValueOnce(new Error('403 Forbidden'));
    await expect(adminService.getStats()).rejects.toThrow('403 Forbidden');
  });

  it('chatbotService rejects on server failure instead of returning canned fallback', async () => {
    vi.spyOn(apiClient, 'post').mockRejectedValueOnce(new Error('429 Too Many Requests'));
    await expect(chatbotService.askQuestion('PAN Card?', 'en')).rejects.toThrow(
      '429 Too Many Requests'
    );
  });
});


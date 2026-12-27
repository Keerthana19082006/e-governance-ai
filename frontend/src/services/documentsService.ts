import apiClient from '../api/client';
import { MOCK_DOCUMENTS } from '../api/mockData';
import { DocumentItem } from '../types';

export const documentsService = {
  async getAllDocuments(): Promise<DocumentItem[]> {
    try {
      const response = await apiClient.get<DocumentItem[]>('/documents');
      if (response.data && response.data.length > 0) return response.data;
      return MOCK_DOCUMENTS;
    } catch {
      return MOCK_DOCUMENTS;
    }
  },

  async getDocumentsForService(serviceName: string): Promise<DocumentItem[]> {
    const docs = await this.getAllDocuments();
    const cleanName = serviceName.toLowerCase();
    return docs.filter((doc) =>
      doc.services.some((s) => cleanName.includes(s.toLowerCase()) || s.toLowerCase().includes(cleanName))
    );
  },
};

export default documentsService;

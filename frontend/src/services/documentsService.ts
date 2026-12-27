import apiClient from '../api/client';
import { DocumentItem } from '../types';

export interface DocumentWritePayload {
  name: string;
  category: DocumentItem['category'];
  description: string;
  acceptableProofs: string[];
  instructions: string;
  services: string[];
  serviceIds?: string[];
  isActive?: boolean;
}

export const documentsService = {
  async getAllDocuments(params?: {
    q?: string;
    category?: string;
    activeOnly?: boolean;
  }): Promise<DocumentItem[]> {
    const queryParams: Record<string, string | boolean> = {};
    if (params?.q) queryParams.q = params.q;
    if (params?.category && params.category !== 'all') queryParams.category = params.category;
    if (params?.activeOnly !== undefined) queryParams.active_only = params.activeOnly;

    const response = await apiClient.get<DocumentItem[]>('/documents', { params: queryParams });
    return response.data;
  },

  async getDocumentsForService(serviceId: string): Promise<DocumentItem[]> {
    const response = await apiClient.get<DocumentItem[]>(
      `/services/${encodeURIComponent(serviceId)}/documents`
    );
    return response.data;
  },

  async createDocument(payload: DocumentWritePayload): Promise<DocumentItem> {
    const response = await apiClient.post<DocumentItem>('/documents', payload);
    return response.data;
  },

  async updateDocument(
    id: string,
    payload: Partial<DocumentWritePayload>
  ): Promise<DocumentItem> {
    const response = await apiClient.put<DocumentItem>(
      `/documents/${encodeURIComponent(id)}`,
      payload
    );
    return response.data;
  },

  async deleteDocument(id: string): Promise<void> {
    await apiClient.delete(`/documents/${encodeURIComponent(id)}`);
  },
};

export default documentsService;

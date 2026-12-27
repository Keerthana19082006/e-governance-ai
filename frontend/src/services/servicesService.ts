import apiClient from '../api/client';
import { ApplicationStep, FAQ, GovernmentService, ServiceCategory } from '../types';

export interface ServiceWritePayload {
  title: string;
  code: string;
  category: ServiceCategory;
  shortDescription: string;
  fullDescription: string;
  eligibility: string[];
  requiredDocuments: string[];
  requiredDocumentsCount?: number;
  processingTime: string;
  fee: string;
  officialPortalUrl: string;
  officialPortalName: string;
  iconName?: string;
  isPopular?: boolean;
  isActive?: boolean;
  steps?: ApplicationStep[];
  faqs?: FAQ[];
}

export const servicesService = {
  async getAllServices(params?: {
    q?: string;
    category?: ServiceCategory | 'all';
    activeOnly?: boolean;
    skip?: number;
    limit?: number;
    sortBy?: 'popular' | 'title' | 'recent';
  }): Promise<GovernmentService[]> {
    const queryParams: Record<string, string | number | boolean> = {};
    if (params?.q) queryParams.q = params.q;
    if (params?.category && params.category !== 'all') queryParams.category = params.category;
    if (params?.activeOnly !== undefined) queryParams.active_only = params.activeOnly;
    if (params?.skip !== undefined) queryParams.skip = params.skip;
    if (params?.limit !== undefined) queryParams.limit = params.limit;
    if (params?.sortBy) queryParams.sort_by = params.sortBy;

    const response = await apiClient.get<GovernmentService[]>('/services', { params: queryParams });
    return response.data;
  },

  async getServiceById(id: string): Promise<GovernmentService> {
    const response = await apiClient.get<GovernmentService>(`/services/${encodeURIComponent(id)}`);
    return response.data;
  },

  async getPopularServices(): Promise<GovernmentService[]> {
    const all = await this.getAllServices({ sortBy: 'popular', limit: 20 });
    return all.filter((s) => s.isPopular);
  },

  async searchServices(
    query: string,
    category?: ServiceCategory | 'all'
  ): Promise<GovernmentService[]> {
    return this.getAllServices({
      q: query.trim() || undefined,
      category: category || 'all',
      limit: 100,
    });
  },

  async createService(payload: ServiceWritePayload): Promise<GovernmentService> {
    const response = await apiClient.post<GovernmentService>('/services', payload);
    return response.data;
  },

  async updateService(
    id: string,
    payload: Partial<ServiceWritePayload>
  ): Promise<GovernmentService> {
    const response = await apiClient.put<GovernmentService>(
      `/services/${encodeURIComponent(id)}`,
      payload
    );
    return response.data;
  },

  async deleteService(id: string): Promise<void> {
    await apiClient.delete(`/services/${encodeURIComponent(id)}`);
  },
};

export default servicesService;

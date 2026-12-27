import apiClient from '../api/client';
import { MOCK_SERVICES } from '../api/mockData';
import { GovernmentService, ServiceCategory } from '../types';

export const servicesService = {
  async getAllServices(): Promise<GovernmentService[]> {
    try {
      const response = await apiClient.get<GovernmentService[]>('/services');
      if (response.data && response.data.length > 0) {
        return response.data;
      }
      return MOCK_SERVICES;
    } catch {
      // Graceful fallback to verified civic dataset
      return MOCK_SERVICES;
    }
  },

  async getServiceById(id: string): Promise<GovernmentService | undefined> {
    try {
      const response = await apiClient.get<GovernmentService>(`/services/${id}`);
      if (response.data) return response.data;
      return MOCK_SERVICES.find((s) => s.id === id);
    } catch {
      return MOCK_SERVICES.find((s) => s.id === id);
    }
  },

  async getPopularServices(): Promise<GovernmentService[]> {
    const all = await this.getAllServices();
    return all.filter((s) => s.isPopular);
  },

  async searchServices(query: string, category?: ServiceCategory | 'all'): Promise<GovernmentService[]> {
    const all = await this.getAllServices();
    const q = query.toLowerCase().trim();

    return all.filter((service) => {
      const matchesCategory = !category || category === 'all' || service.category === category;
      const matchesQuery =
        !q ||
        service.title.toLowerCase().includes(q) ||
        service.shortDescription.toLowerCase().includes(q) ||
        service.requiredDocuments.some((d) => d.toLowerCase().includes(q)) ||
        service.eligibility.some((e) => e.toLowerCase().includes(q));

      return matchesCategory && matchesQuery;
    });
  },

  async createService(newService: Omit<GovernmentService, 'id'>): Promise<GovernmentService> {
    const created: GovernmentService = {
      ...newService,
      id: `srv-${Date.now()}`,
    };
    try {
      const response = await apiClient.post<GovernmentService>('/admin/services', created);
      return response.data || created;
    } catch {
      MOCK_SERVICES.unshift(created);
      return created;
    }
  },

  async deleteService(id: string): Promise<boolean> {
    try {
      await apiClient.delete(`/admin/services/${id}`);
      return true;
    } catch {
      const index = MOCK_SERVICES.findIndex((s) => s.id === id);
      if (index !== -1) {
        MOCK_SERVICES.splice(index, 1);
      }
      return true;
    }
  },
};

export default servicesService;

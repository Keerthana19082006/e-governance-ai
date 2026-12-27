import apiClient from '../api/client';
import { MOCK_ADMIN_STATS } from '../api/mockData';
import { AdminStats } from '../types';

export const adminService = {
  async getStats(): Promise<AdminStats> {
    try {
      const response = await apiClient.get<AdminStats>('/admin/stats');
      if (response.data) return response.data;
      return MOCK_ADMIN_STATS;
    } catch {
      return MOCK_ADMIN_STATS;
    }
  },
};

export default adminService;

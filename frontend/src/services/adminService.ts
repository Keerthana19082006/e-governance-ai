import apiClient from '../api/client';
import { AdminStats, AuditLog, User, UserRole } from '../types';

export const adminService = {
  async getStats(): Promise<AdminStats> {
    const response = await apiClient.get<AdminStats>('/admin/stats');
    return response.data;
  },

  async getLogs(params?: {
    limit?: number;
    skip?: number;
    action?: string;
    entityType?: string;
  }): Promise<AuditLog[]> {
    const queryParams: Record<string, string | number> = {};
    if (params?.limit !== undefined) queryParams.limit = params.limit;
    if (params?.skip !== undefined) queryParams.skip = params.skip;
    if (params?.action) queryParams.action = params.action;
    if (params?.entityType) queryParams.entity_type = params.entityType;

    const response = await apiClient.get<AuditLog[]>('/admin/logs', { params: queryParams });
    return response.data;
  },

  async getUsers(params?: {
    q?: string;
    role?: 'all' | 'citizen' | 'admin';
    skip?: number;
    limit?: number;
  }): Promise<User[]> {
    const queryParams: Record<string, string | number> = {};
    if (params?.q) queryParams.q = params.q;
    if (params?.role) queryParams.role = params.role;
    if (params?.skip !== undefined) queryParams.skip = params.skip;
    if (params?.limit !== undefined) queryParams.limit = params.limit;

    const response = await apiClient.get<User[]>('/admin/users', { params: queryParams });
    return response.data;
  },

  async updateUserRole(userId: string, role: UserRole): Promise<User> {
    const response = await apiClient.patch<User>(
      `/admin/users/${encodeURIComponent(userId)}/role`,
      { role }
    );
    return response.data;
  },

  async updateUserStatus(userId: string, isActive: boolean): Promise<User> {
    const response = await apiClient.patch<User>(
      `/admin/users/${encodeURIComponent(userId)}/status`,
      { isActive }
    );
    return response.data;
  },
};

export default adminService;

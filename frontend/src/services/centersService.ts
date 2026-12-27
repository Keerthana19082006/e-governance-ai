import apiClient from '../api/client';
import { CenterType, ServiceCenter } from '../types';

export interface CenterWritePayload {
  name: string;
  type: CenterType;
  address: string;
  city: string;
  state: string;
  pincode: string;
  lat: number;
  lng: number;
  phone: string;
  email?: string | null;
  openingHours: string;
  workingDays: string;
  servicesOffered: string[];
  isActive?: boolean;
}

export function calculateDistanceKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const earthRadiusKm = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(earthRadiusKm * c * 10) / 10;
}

export const centersService = {
  async getAllCenters(userCoords?: { lat: number; lng: number }): Promise<ServiceCenter[]> {
    const params: Record<string, string | number> = {};
    if (userCoords) {
      params.latitude = userCoords.lat;
      params.longitude = userCoords.lng;
    }
    const response = await apiClient.get<ServiceCenter[]>('/centers', { params });
    return response.data;
  },

  async filterCenters(
    query: string,
    type: CenterType | 'all',
    userCoords?: { lat: number; lng: number },
    radiusKm?: number
  ): Promise<ServiceCenter[]> {
    const q = query.trim();

    let centers: ServiceCenter[];
    if (userCoords && radiusKm !== undefined) {
      const params: Record<string, string | number> = {
        latitude: userCoords.lat,
        longitude: userCoords.lng,
        radius: radiusKm,
      };
      if (type !== 'all') params.type = type;
      const response = await apiClient.get<ServiceCenter[]>('/centers/nearby', { params });
      centers = response.data;
      if (q) {
        const lower = q.toLowerCase();
        centers = centers.filter(
          (c) =>
            c.name.toLowerCase().includes(lower) ||
            c.city.toLowerCase().includes(lower) ||
            c.address.toLowerCase().includes(lower) ||
            c.pincode.includes(lower) ||
            c.servicesOffered.some((s) => s.toLowerCase().includes(lower))
        );
      }
      return centers;
    }

    const params: Record<string, string | number> = {};
    if (userCoords) {
      params.latitude = userCoords.lat;
      params.longitude = userCoords.lng;
    }
    if (type !== 'all') params.type = type;
    if (q) params.q = q;

    const response = await apiClient.get<ServiceCenter[]>('/centers', { params });
    return response.data;
  },

  async addCenter(center: CenterWritePayload): Promise<ServiceCenter> {
    const response = await apiClient.post<ServiceCenter>('/centers', center);
    return response.data;
  },

  async updateCenter(
    id: string,
    center: Partial<CenterWritePayload>
  ): Promise<ServiceCenter> {
    const response = await apiClient.put<ServiceCenter>(
      `/centers/${encodeURIComponent(id)}`,
      center
    );
    return response.data;
  },

  async deleteCenter(id: string): Promise<void> {
    await apiClient.delete(`/centers/${encodeURIComponent(id)}`);
  },
};

export default centersService;

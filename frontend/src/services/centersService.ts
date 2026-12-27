import apiClient from '../api/client';
import { MOCK_CENTERS } from '../api/mockData';
import { ServiceCenter, CenterType } from '../types';

export function calculateDistanceKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371; // Radius of the earth in km
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(R * c * 10) / 10;
}

export const centersService = {
  async getAllCenters(userCoords?: { lat: number; lng: number }): Promise<ServiceCenter[]> {
    let centers = [...MOCK_CENTERS];
    try {
      const params: Record<string, string | number> = {};
      if (userCoords) {
        params.latitude = userCoords.lat;
        params.longitude = userCoords.lng;
      }
      const response = await apiClient.get<ServiceCenter[]>('/centers', { params });
      if (response.data && response.data.length > 0) {
        centers = response.data;
      }
    } catch {
      // Fallback to MOCK_CENTERS
    }

    if (userCoords) {
      centers = centers.map((c) => ({
        ...c,
        distanceKm: c.distanceKm ?? calculateDistanceKm(userCoords.lat, userCoords.lng, c.lat, c.lng),
      }));
      centers.sort((a, b) => (a.distanceKm ?? 99999) - (b.distanceKm ?? 99999));
    }

    return centers;
  },

  async filterCenters(
    query: string,
    type: CenterType | 'all',
    userCoords?: { lat: number; lng: number },
    radiusKm?: number
  ): Promise<ServiceCenter[]> {
    let centers = [...MOCK_CENTERS];
    const q = query.toLowerCase().trim();

    try {
      const params: Record<string, string | number> = {};
      if (userCoords) {
        params.latitude = userCoords.lat;
        params.longitude = userCoords.lng;
      }
      if (type !== 'all') {
        params.type = type;
      }
      if (q) {
        params.q = q;
      }

      const response = await apiClient.get<ServiceCenter[]>('/centers', { params });
      if (response.data && response.data.length > 0) {
        centers = response.data;
      }
    } catch {
      // Fallback to MOCK_CENTERS
    }

    // Ensure distance is accurately computed with respect to userCoords
    if (userCoords) {
      centers = centers.map((c) => ({
        ...c,
        distanceKm: c.distanceKm ?? calculateDistanceKm(userCoords.lat, userCoords.lng, c.lat, c.lng),
      }));
      // Strictly sort by ascending distance (nearest first)
      centers.sort((a, b) => (a.distanceKm ?? 99999) - (b.distanceKm ?? 99999));
    }

    // Client-side fallback filter matching
    const filtered = centers.filter((c) => {
      const matchesType = type === 'all' || c.type === type;
      const matchesQuery =
        !q ||
        c.name.toLowerCase().includes(q) ||
        c.city.toLowerCase().includes(q) ||
        c.address.toLowerCase().includes(q) ||
        c.pincode.includes(q) ||
        c.servicesOffered.some((s) => s.toLowerCase().includes(q));

      const matchesRadius =
        !radiusKm || (c.distanceKm !== undefined && c.distanceKm !== null && c.distanceKm <= radiusKm);

      return matchesType && matchesQuery && matchesRadius;
    });

    if (userCoords) {
      filtered.sort((a, b) => (a.distanceKm ?? 99999) - (b.distanceKm ?? 99999));
    }

    return filtered;
  },

  async addCenter(center: Omit<ServiceCenter, 'id'>): Promise<ServiceCenter> {
    const created: ServiceCenter = {
      ...center,
      id: `cnt-${Date.now()}`,
    };
    try {
      const response = await apiClient.post<ServiceCenter>('/admin/centers', created);
      return response.data || created;
    } catch {
      MOCK_CENTERS.unshift(created);
      return created;
    }
  },
};

export default centersService;

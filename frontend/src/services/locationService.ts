import apiClient from '../api/client';

export interface PlaceSuggestion {
  id: string;
  displayName: string;
  mainText: string;
  secondaryText: string;
  lat: number;
  lng: number;
}

export interface UserLocation {
  label: string;
  lat: number;
  lng: number;
  city?: string;
  state?: string;
  pincode?: string;
  isGps?: boolean;
}

export const locationService = {
  // Search places across India like Google Maps suggestions using OpenStreetMap Nominatim
  async searchPlaces(query: string): Promise<PlaceSuggestion[]> {
    const q = query.trim();
    if (!q || q.length < 2) return [];

    try {
      const url = `https://nominatim.openstreetmap.org/search?format=json&countrycodes=in&addressdetails=1&limit=6&q=${encodeURIComponent(
        q
      )}`;
      const response = await fetch(url, {
        headers: {
          'Accept-Language': 'en',
        },
      });

      if (!response.ok) return [];
      const data = await response.json();

      return data.map((item: any) => {
        const parts = (item.display_name || '').split(',').map((s: string) => s.trim());
        const mainText = parts[0] || q;
        const secondaryText = parts.slice(1, 4).join(', ');

        return {
          id: String(item.place_id || item.osm_id || Math.random()),
          displayName: item.display_name,
          mainText,
          secondaryText: secondaryText || 'India',
          lat: parseFloat(item.lat),
          lng: parseFloat(item.lon),
        };
      });
    } catch {
      return [];
    }
  },

  // Auto-detect location: tries browser GPS first, then falls back to IP geolocation
  async detectLocation(): Promise<UserLocation> {
    // 1. Try Browser GPS
    if (typeof navigator !== 'undefined' && navigator.geolocation) {
      try {
        const position = await new Promise<GeolocationPosition>((resolve, reject) => {
          navigator.geolocation.getCurrentPosition(resolve, reject, {
            timeout: 5000,
            maximumAge: 60000,
            enableHighAccuracy: true,
          });
        });

        const lat = position.coords.latitude;
        const lng = position.coords.longitude;

        // Reverse geocode to get human-friendly locality name
        try {
          const revUrl = `https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}`;
          const revRes = await fetch(revUrl, {
            headers: { 'Accept-Language': 'en' },
          });
          if (revRes.ok) {
            const revData = await revRes.json();
            const addr = revData.address || {};
            const town =
              addr.suburb ||
              addr.neighbourhood ||
              addr.village ||
              addr.town ||
              addr.city ||
              addr.county ||
              'Your GPS Location';
            const state = addr.state || '';
            const label = state ? `${town}, ${state}` : town;

            return {
              label,
              lat,
              lng,
              city: town,
              state,
              pincode: addr.postcode,
              isGps: true,
            };
          }
        } catch {
          // If reverse geocoding fails, still return GPS coordinates
        }

        return {
          label: 'Your Current GPS Location',
          lat,
          lng,
          isGps: true,
        };
      } catch {
        // Geolocation denied, unavailable, or timed out -> fall through to IP detection
      }
    }

    // 2. Try Backend IP Geolocation endpoint
    try {
      const response = await apiClient.get<any>('/centers/detect-location');
      if (response.data && response.data.lat && response.data.lng) {
        return {
          label: response.data.label || `${response.data.city}, ${response.data.state}`,
          lat: response.data.lat,
          lng: response.data.lng,
          city: response.data.city,
          state: response.data.state,
          pincode: response.data.pincode,
          isGps: false,
        };
      }
    } catch {
      // Backend fallback
    }

    // 3. Fallback to Koothanallur / Tamil Nadu
    return {
      label: 'Koothanallur, Tamil Nadu',
      lat: 10.7012,
      lng: 79.5345,
      city: 'Koothanallur',
      state: 'Tamil Nadu',
      pincode: '614101',
      isGps: false,
    };
  },
};

export default locationService;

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

export type GeolocationAttemptStatus =
  | 'granted'
  | 'denied'
  | 'unavailable'
  | 'timeout'
  | 'unsupported';

export interface GeolocationAttemptResult {
  status: GeolocationAttemptStatus;
  coords?: { lat: number; lng: number };
  errorMessage?: string;
}

export function isValidCoordinates(lat: number, lng: number): boolean {
  return (
    typeof lat === 'number' &&
    typeof lng === 'number' &&
    Number.isFinite(lat) &&
    Number.isFinite(lng) &&
    lat >= -90 &&
    lat <= 90 &&
    lng >= -180 &&
    lng <= 180
  );
}

export const locationService = {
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

      return data
        .map((item: {
          place_id?: number;
          osm_id?: number;
          display_name?: string;
          lat: string;
          lon: string;
        }) => {
          const parts = (item.display_name || '').split(',').map((s: string) => s.trim());
          const mainText = parts[0] || q;
          const secondaryText = parts.slice(1, 4).join(', ');
          const lat = parseFloat(item.lat);
          const lng = parseFloat(item.lon);

          return {
            id: String(item.place_id || item.osm_id || Math.random()),
            displayName: item.display_name || q,
            mainText,
            secondaryText: secondaryText || 'India',
            lat,
            lng,
          };
        })
        .filter((place: PlaceSuggestion) => isValidCoordinates(place.lat, place.lng));
    } catch {
      return [];
    }
  },

  async requestBrowserGeolocation(options?: {
    timeoutMs?: number;
  }): Promise<GeolocationAttemptResult> {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      return {
        status: 'unsupported',
        errorMessage: 'Browser geolocation is not supported in this browser.',
      };
    }

    try {
      const position = await new Promise<GeolocationPosition>((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(resolve, reject, {
          timeout: options?.timeoutMs ?? 8000,
          maximumAge: 60000,
          enableHighAccuracy: true,
        });
      });

      const lat = position.coords.latitude;
      const lng = position.coords.longitude;
      if (!isValidCoordinates(lat, lng)) {
        return {
          status: 'unavailable',
          errorMessage: 'Received invalid GPS coordinates from browser.',
        };
      }

      return {
        status: 'granted',
        coords: { lat, lng },
      };
    } catch (err) {
      const code =
        err && typeof err === 'object' && 'code' in err
          ? Number((err as { code?: unknown }).code)
          : 0;
      if (code === 1) {
        return {
          status: 'denied',
          errorMessage: 'Location permission was denied. Please enter your city, district, or PIN code.',
        };
      }
      if (code === 3) {
        return {
          status: 'timeout',
          errorMessage: 'Location request timed out. You can enter your city, district, or PIN code.',
        };
      }
      return {
        status: 'unavailable',
        errorMessage: 'Unable to determine your GPS location. Enter your city, district, or PIN code.',
      };
    }
  },

  async detectLocation(): Promise<UserLocation | null> {
    const geo = await this.requestBrowserGeolocation({ timeoutMs: 6000 });
    if (geo.status === 'granted' && geo.coords) {
      const { lat, lng } = geo.coords;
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
        // Reverse geocoding failure still leaves valid coordinates
      }

      return {
        label: 'Your Current GPS Location',
        lat,
        lng,
        isGps: true,
      };
    }

    // Fallback to backend public IP geolocation only when server returns valid coordinates
    try {
      const response = await apiClient.get<{
        detected?: boolean;
        lat?: number | null;
        lng?: number | null;
        label?: string | null;
        city?: string | null;
        state?: string | null;
        pincode?: string | null;
      }>('/centers/detect-location');

      if (
        response.data?.detected &&
        typeof response.data.lat === 'number' &&
        typeof response.data.lng === 'number' &&
        isValidCoordinates(response.data.lat, response.data.lng)
      ) {
        return {
          label:
            response.data.label ||
            [response.data.city, response.data.state].filter(Boolean).join(', ') ||
            'Detected Locality',
          lat: response.data.lat,
          lng: response.data.lng,
          city: response.data.city || undefined,
          state: response.data.state || undefined,
          pincode: response.data.pincode || undefined,
          isGps: false,
        };
      }
    } catch {
      // Ignore backend IP detection failure
    }

    return null;
  },
};

export default locationService;

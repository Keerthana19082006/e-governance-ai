import React, { useEffect, useRef, useCallback } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { ExternalLink, Phone, Clock, Maximize2, Crosshair, Navigation, Sparkles } from 'lucide-react';
import { ServiceCenter, CenterType } from '../types';

// Fix Leaflet's default icon URL paths if fallback is ever triggered
delete (L.Icon.Default.prototype as unknown as { _getIconUrl?: unknown })._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

interface MapViewProps {
  centers: ServiceCenter[];
  selectedCenter: ServiceCenter | null;
  onSelectCenter: (center: ServiceCenter) => void;
  userCoords?: { lat: number; lng: number } | null;
  userLocationName?: string;
}

// Color scheme based on center type
const TYPE_COLORS: Record<CenterType, string> = {
  aadhaar: '#00A6A6', // Teal
  passport: '#2563EB', // Blue
  csc: '#D97706',     // Amber
  eseva: '#059669',   // Emerald
  taluk: '#7C3AED',   // Purple
};

// Custom modern SVG civic pin marker
const createCivicIcon = (
  isSelected: boolean,
  isNearest: boolean = false,
  isUser: boolean = false,
  type: CenterType = 'csc'
) => {
  const pinColor = isUser
    ? '#2563EB'
    : isSelected
    ? '#DC2626'
    : isNearest
    ? '#059669'
    : TYPE_COLORS[type] || '#00A6A6';

  const size = isSelected || isNearest || isUser ? 42 : 34;

  const svgHtml = `
    <div style="
      position: relative;
      width: ${size}px;
      height: ${size}px;
      display: flex;
      align-items: center;
      justify-content: center;
      filter: drop-shadow(0 4px 6px rgba(0,0,0,0.35));
      cursor: pointer;
    ">
      <svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="${pinColor}">
        <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>
      </svg>
      ${
        isSelected
          ? `<div style="position: absolute; top: 0px; right: 0px; width: 12px; height: 12px; background: #F59E0B; border-radius: 50%; border: 2px solid white; box-shadow: 0 0 8px #F59E0B;"></div>`
          : isNearest
          ? `<div style="position: absolute; top: 0px; right: 0px; width: 12px; height: 12px; background: #10B981; border-radius: 50%; border: 2px solid white; box-shadow: 0 0 8px #10B981;"></div>`
          : ''
      }
      ${
        isUser
          ? `<div style="position: absolute; top: 0px; right: 0px; width: 12px; height: 12px; background: #60A5FA; border-radius: 50%; border: 2px solid white; box-shadow: 0 0 8px #60A5FA;"></div>`
          : ''
      }
    </div>
  `;

  return L.divIcon({
    html: svgHtml,
    className: 'custom-civic-marker',
    iconSize: [size, size],
    iconAnchor: [size / 2, size],
    popupAnchor: [0, -size + 4],
  });
};

// Internal Map Controller to handle resizing, flying to selection/user location, and opening popups
const MapController: React.FC<{
  selectedCenter: ServiceCenter | null;
  centers: ServiceCenter[];
  userCoords?: { lat: number; lng: number } | null;
  markersMapRef: React.MutableRefObject<Map<string, L.Marker>>;
}> = ({ selectedCenter, centers, userCoords, markersMapRef }) => {
  const map = useMap();
  const lastSelectedIdRef = useRef<string | null>(null);
  const lastCoordsRef = useRef<string | null>(null);

  // Invalidate map size on mount and window resize so tiles never stay grey or misplaced
  useEffect(() => {
    const t1 = setTimeout(() => map.invalidateSize(), 150);
    const t2 = setTimeout(() => map.invalidateSize(), 500);

    const handleResize = () => {
      map.invalidateSize();
    };

    window.addEventListener('resize', handleResize);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      window.removeEventListener('resize', handleResize);
    };
  }, [map]);

  // When userCoords changes, fly towards user location and fit the nearest centers
  useEffect(() => {
    if (!userCoords) return;
    const coordsKey = `${userCoords.lat.toFixed(4)},${userCoords.lng.toFixed(4)}`;
    if (lastCoordsRef.current === coordsKey) return;
    lastCoordsRef.current = coordsKey;

    if (centers.length > 0) {
      // Find nearest centers (top 3)
      const nearbyPoints: [number, number][] = [
        [userCoords.lat, userCoords.lng],
        ...centers.slice(0, 3).map((c) => [c.lat, c.lng] as [number, number]),
      ];
      const bounds = L.latLngBounds(nearbyPoints);
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 14 });
    } else {
      map.flyTo([userCoords.lat, userCoords.lng], 13, { duration: 1.0 });
    }
  }, [userCoords, centers, map]);

  // Recenter when selectedCenter changes
  useEffect(() => {
    if (!selectedCenter) return;
    if (lastSelectedIdRef.current === selectedCenter.id) return;
    lastSelectedIdRef.current = selectedCenter.id;

    map.flyTo([selectedCenter.lat, selectedCenter.lng], 14, {
      duration: 1.0,
      easeLinearity: 0.25,
    });

    const popupTimeout = setTimeout(() => {
      const marker = markersMapRef.current.get(selectedCenter.id);
      if (marker && !marker.isPopupOpen()) {
        marker.openPopup();
      }
    }, 300);

    return () => clearTimeout(popupTimeout);
  }, [selectedCenter, map, markersMapRef]);

  return null;
};

// Action controller for toolbar buttons (Fit all, My location, Focus Nearest)
const MapActionsToolbar: React.FC<{
  centers: ServiceCenter[];
  userCoords?: { lat: number; lng: number } | null;
  onSelectNearest?: () => void;
}> = ({ centers, userCoords, onSelectNearest }) => {
  const map = useMap();

  const handleFitAll = () => {
    if (centers.length === 0) return;
    const points: [number, number][] = centers.map((c) => [c.lat, c.lng]);
    if (userCoords) {
      points.push([userCoords.lat, userCoords.lng]);
    }
    const bounds = L.latLngBounds(points);
    map.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 });
  };

  const handleGoToUser = () => {
    if (!userCoords) return;
    map.flyTo([userCoords.lat, userCoords.lng], 13, { duration: 1.0 });
  };

  return (
    <div className="absolute top-3 right-3 z-[1000] flex items-center gap-1.5 flex-wrap justify-end">
      {centers.length > 0 && centers[0].distanceKm != null && (
        <button
          type="button"
          onClick={onSelectNearest}
          className="px-2.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white shadow-md text-[11px] font-bold flex items-center gap-1.5 transition-all active:scale-95"
          title="Zoom to the nearest center"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>Nearest ({centers[0].distanceKm} km)</span>
        </button>
      )}

      <button
        type="button"
        onClick={handleFitAll}
        className="px-2.5 py-1.5 rounded-xl bg-white/95 dark:bg-navy-900/95 backdrop-blur-md border border-slate-200 dark:border-navy-700 shadow-md hover:shadow-lg text-[11px] font-bold text-navy-900 dark:text-white hover:text-teal flex items-center gap-1.5 transition-all active:scale-95"
        title="Fit all centers in view"
      >
        <Maximize2 className="w-3.5 h-3.5 text-teal" />
        <span className="hidden sm:inline">Fit All ({centers.length})</span>
      </button>

      {userCoords && (
        <button
          type="button"
          onClick={handleGoToUser}
          className="p-1.5 rounded-xl bg-white/95 dark:bg-navy-900/95 backdrop-blur-md border border-slate-200 dark:border-navy-700 shadow-md hover:shadow-lg text-navy-900 dark:text-white hover:text-teal transition-all active:scale-95"
          title="Center on my location"
        >
          <Crosshair className="w-4 h-4 text-teal" />
        </button>
      )}
    </div>
  );
};

export const MapView: React.FC<MapViewProps> = ({
  centers,
  selectedCenter,
  onSelectCenter,
  userCoords,
  userLocationName = 'Your Location',
}) => {
  const markersMapRef = useRef<Map<string, L.Marker>>(new Map());

  // Determine initial center
  const initialCenter: [number, number] = userCoords
    ? [userCoords.lat, userCoords.lng]
    : selectedCenter
    ? [selectedCenter.lat, selectedCenter.lng]
    : centers.length > 0
    ? [centers[0].lat, centers[0].lng]
    : [13.0827, 80.2707]; // Chennai default

  const initialZoom = selectedCenter ? 13 : centers.length > 1 ? 11 : 12;

  const setMarkerRef = useCallback((id: string, marker: L.Marker | null) => {
    if (marker) {
      markersMapRef.current.set(id, marker);
    } else {
      markersMapRef.current.delete(id);
    }
  }, []);

  const nearestCenterId = centers.length > 0 && centers[0].distanceKm != null ? centers[0].id : null;

  return (
    <div className="w-full h-full min-h-[460px] rounded-2xl overflow-hidden shadow-civic border border-slate-200 dark:border-navy-700 relative z-10 bg-slate-100 dark:bg-navy-950">
      <MapContainer
        center={initialCenter}
        zoom={initialZoom}
        scrollWheelZoom={true}
        className="w-full h-full"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          maxZoom={19}
        />

        {/* Map Logic & Controller */}
        <MapController
          selectedCenter={selectedCenter}
          centers={centers}
          userCoords={userCoords}
          markersMapRef={markersMapRef}
        />

        {/* Action Toolbar */}
        <MapActionsToolbar
          centers={centers}
          userCoords={userCoords}
          onSelectNearest={() => {
            if (centers.length > 0) {
              onSelectCenter(centers[0]);
            }
          }}
        />

        {/* User Current Location Marker & Radius Circle */}
        {userCoords && (
          <>
            <Circle
              center={[userCoords.lat, userCoords.lng]}
              radius={5000} // 5 km radius circle
              pathOptions={{
                color: '#2563EB',
                fillColor: '#3B82F6',
                fillOpacity: 0.08,
                weight: 1.5,
                dashArray: '4, 6',
              }}
            />
            <Marker
              position={[userCoords.lat, userCoords.lng]}
              icon={createCivicIcon(false, false, true)}
            >
              <Popup>
                <div className="p-0.5 max-w-[200px]">
                  <div className="text-xs font-bold text-navy-900 dark:text-white flex items-center gap-1.5 mb-1">
                    <Navigation className="w-3.5 h-3.5 text-blue-600" />
                    <span>{userLocationName}</span>
                  </div>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">
                    Distances are measured from this reference point.
                  </p>
                </div>
              </Popup>
            </Marker>
          </>
        )}

        {/* Center Markers */}
        {centers.map((center) => {
          const isSelected = selectedCenter?.id === center.id;
          const isNearest = center.id === nearestCenterId;

          return (
            <Marker
              key={center.id}
              position={[center.lat, center.lng]}
              icon={createCivicIcon(isSelected, isNearest, false, center.type)}
              ref={(ref) => setMarkerRef(center.id, ref)}
              eventHandlers={{
                click: () => onSelectCenter(center),
              }}
            >
              <Popup>
                <div className="p-0.5 max-w-[240px]">
                  <div className="flex items-center justify-between gap-1 mb-1">
                    <span className="inline-block px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-teal-50 dark:bg-teal-900/40 text-teal-700 dark:text-teal-300 border border-teal-200 dark:border-teal-800">
                      {center.type.toUpperCase()}
                    </span>
                    {center.distanceKm != null && (
                      <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
                        isNearest
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                          : 'text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-navy-800'
                      }`}>
                        {isNearest ? '★ ' : ''}{center.distanceKm} km away
                      </span>
                    )}
                  </div>

                  <h4 className="text-xs font-bold text-navy-900 dark:text-white mb-1 leading-snug">
                    {center.name}
                  </h4>
                  <p className="text-[11px] text-slate-600 dark:text-slate-300 mb-2 leading-tight">
                    {center.address}, {center.city} - {center.pincode}
                  </p>

                  <div className="space-y-1 text-[10px] text-slate-500 dark:text-slate-400 mb-2.5">
                    <div className="flex items-center gap-1.5">
                      <Clock className="w-3 h-3 text-teal shrink-0" />
                      <span>{center.openingHours || 'Operating hours not verified'}</span>
                    </div>
                    {center.phone && (
                      <div className="flex items-center gap-1.5">
                        <Phone className="w-3 h-3 text-teal shrink-0" />
                        <span>{center.phone}</span>
                      </div>
                    )}
                  </div>

                  <a
                    href={`https://www.google.com/maps/dir/?api=1&destination=${center.lat},${center.lng}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-[11px] font-bold text-teal hover:underline"
                  >
                    <span>Get Directions</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
};

export default MapView;

import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import '../i18n';
import { ToastProvider } from '../context/ToastContext';
import NearbyCentersPage from '../pages/Centers/NearbyCentersPage';
import centersService from '../services/centersService';
import locationService, { isValidCoordinates } from '../services/locationService';

describe('Location detection and NearbyCentersPage behavior', () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('validates geographical coordinates and handles geolocation permission denial safely', async () => {
    expect(isValidCoordinates(13.0827, 80.2707)).toBe(true);
    expect(isValidCoordinates(95, 80)).toBe(false);
    expect(isValidCoordinates(13, -190)).toBe(false);
    expect(isValidCoordinates(Number.NaN, 80)).toBe(false);

    const mockGeo = {
      getCurrentPosition: vi.fn((_ok: PositionCallback, errCb: PositionErrorCallback) => {
        errCb({
          code: 1,
          message: 'User denied Geolocation',
          PERMISSION_DENIED: 1,
          POSITION_UNAVAILABLE: 2,
          TIMEOUT: 3,
        } as GeolocationPositionError);
      }),
    };
    Object.defineProperty(navigator, 'geolocation', {
      configurable: true,
      value: mockGeo,
    });

    const result = await locationService.requestBrowserGeolocation();
    expect(result.status).toBe('denied');
    expect(result.errorMessage).toMatch(/denied/i);
  });

  it('NearbyCentersPage prompts manual location on denial without faking Chennai or New Delhi centers', async () => {
    vi.spyOn(locationService, 'detectLocation').mockResolvedValueOnce(null);
    const filterSpy = vi.spyOn(centersService, 'filterCenters').mockResolvedValue([]);

    render(
      <MemoryRouter>
        <ToastProvider>
          <NearbyCentersPage />
        </ToastProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(
        screen.getByText(/Browser geolocation was denied or is unavailable/i)
      ).toBeInTheDocument();
      expect(
        screen.getByText('Location required to find nearby centers')
      ).toBeInTheDocument();
    });

    expect(filterSpy).not.toHaveBeenCalled();
    expect(screen.queryByText('Nearest to You')).not.toBeInTheDocument();
    expect(screen.queryByText(/km away/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/New Delhi/i)).not.toBeInTheDocument();
  });
});


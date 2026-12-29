import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import '../i18n';
import ChatWindow from '../components/ChatWindow';
import DocumentChecklist from '../components/DocumentChecklist';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import AdminUsersPage from '../pages/Admin/AdminUsersPage';
import adminService from '../services/adminService';
import chatbotService from '../services/chatbotService';
import documentsService from '../services/documentsService';
import locationService from '../services/locationService';
import servicesService from '../services/servicesService';

describe('Component API integration & error states', () => {
  it('DocumentChecklist renders API-returned error state when backend fails', async () => {
    vi.spyOn(servicesService, 'getAllServices').mockRejectedValueOnce(
      new Error('Backend unreachable')
    );

    render(
      <MemoryRouter>
        <DocumentChecklist />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Backend Unavailable')).toBeInTheDocument();
      expect(screen.getByText('Backend unreachable')).toBeInTheDocument();
    });
  });

  it('DocumentChecklist fetches relational documents for selected service', async () => {
    vi.spyOn(servicesService, 'getAllServices').mockResolvedValueOnce([
      {
        id: 'pan-card',
        title: 'PAN Card',
        code: 'IN-ITD-001',
        category: 'identity',
        shortDescription: 'Tax ID',
        fullDescription: 'Full tax ID',
        eligibility: ['Indian citizen'],
        requiredDocuments: ['Aadhaar Card'],
        requiredDocumentsCount: 1,
        processingTime: '10 days',
        fee: 'Free',
        officialPortalUrl: 'https://nsdl.com',
        officialPortalName: 'NSDL',
        iconName: 'CreditCard',
        steps: [],
        faqs: [],
      },
    ]);
    vi.spyOn(documentsService, 'getDocumentsForService').mockResolvedValueOnce([
      {
        id: 'doc-aadhaar',
        name: 'Aadhaar Card / e-Aadhaar',
        category: 'identity',
        description: '12-digit biometric ID',
        acceptableProofs: ['PVC Card'],
        instructions: 'Link mobile number',
        services: ['PAN Card'],
        serviceIds: ['pan-card'],
      },
    ]);

    render(
      <MemoryRouter>
        <DocumentChecklist initialServiceId="pan-card" />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Aadhaar Card / e-Aadhaar')).toBeInTheDocument();
    });
  });

  it('AdminUsersPage loads users from adminService instead of hardcoded INITIAL_USERS', async () => {
    vi.spyOn(adminService, 'getUsers').mockResolvedValueOnce([
      {
        id: 'real-db-usr-99',
        name: 'Verified DB Citizen',
        email: 'verified.db@gov.in',
        role: 'citizen',
        authProvider: 'google',
        isActive: true,
        savedServiceIds: ['pan-card'],
        createdAt: '2026-05-01T10:00:00Z',
      },
    ]);

    render(
      <MemoryRouter>
        <AuthProvider>
          <ToastProvider>
            <AdminUsersPage />
          </ToastProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Verified DB Citizen')).toBeInTheDocument();
    });
    expect(screen.queryByText('Karthik Venkatesh')).not.toBeInTheDocument();
  });

  it('ChatWindow tracks conversationId across turns and blocks unsafe javascript: markdown links', async () => {
    const askSpy = vi
      .spyOn(chatbotService, 'askQuestion')
      .mockResolvedValueOnce({
        answer: 'Here is [NSDL](https://nsdl.com) and unsafe [bad](javascript:alert(1)).',
        language: 'en',
        conversationId: 'conv_abc123',
        sessionId: 'sess_xyz',
        suggestedActions: [],
      })
      .mockResolvedValueOnce({
        answer: 'Follow-up response',
        language: 'en',
        conversationId: 'conv_abc123',
        suggestedActions: [],
      });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ChatWindow />
      </MemoryRouter>
    );

    const input = screen.getByPlaceholderText(/Ask a question/i);
    await user.type(input, 'PAN Card docs');
    await user.click(screen.getByRole('button', { name: 'Send query' }));

    await waitFor(() => {
      expect(screen.getByRole('link', { name: 'NSDL' })).toHaveAttribute('href', 'https://nsdl.com');
    });
    expect(screen.queryByRole('link', { name: 'bad' })).not.toBeInTheDocument();

    await user.type(input, 'And fee?');
    await user.click(screen.getByRole('button', { name: 'Send query' }));

    await waitFor(() => {
      expect(askSpy).toHaveBeenNthCalledWith(2, 'And fee?', 'en', 'conv_abc123', undefined);
    });
  });

  it('ChatWindow renders multiple service links separately and inserts spacing between adjacent markdown links', async () => {
    vi.spyOn(chatbotService, 'askQuestion').mockResolvedValueOnce({
      answer:
        'See [View Aadhaar](/services/aadhaar-update)[View PM-JAY](/services/pm-jay) or visit https://services.india.gov.in.',
      language: 'en',
      conversationId: 'conv-links-1',
      suggestedActions: [
        { label: 'View Aadhaar Enrolment & Detail Update', action: '/services/aadhaar-update' },
        { label: 'View Ayushman Bharat PM-JAY & ABHA Health Card', action: '/services/pm-jay' },
      ],
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ChatWindow />
      </MemoryRouter>
    );

    await user.type(screen.getByPlaceholderText(/Ask a question/i), 'Aadhaar and PM-JAY');
    await user.click(screen.getByRole('button', { name: 'Send query' }));

    await waitFor(() => {
      const list = screen.getByRole('list');
      const items = list.querySelectorAll('[role="listitem"]');
      expect(items.length).toBe(2);
      expect(items[0]).toHaveTextContent('View Aadhaar Enrolment & Detail Update');
      expect(items[1]).toHaveTextContent('View Ayushman Bharat PM-JAY & ABHA Health Card');
    });

    const inlineA = screen.getByRole('link', { name: 'View Aadhaar' });
    const inlineB = screen.getByRole('link', { name: 'View PM-JAY' });
    expect(inlineA.parentElement?.textContent).not.toContain('View AadhaarView PM-JAY');
    expect(inlineA.parentElement?.textContent).toContain('View Aadhaar View PM-JAY');
    expect(inlineB).toHaveAttribute('href', '/services/pm-jay');
    expect(
      screen.getByRole('link', { name: 'https://services.india.gov.in' })
    ).toBeInTheDocument();
  });

  it('ChatWindow requests browser geolocation for nearby centers and handles denial with manual fallback', async () => {
    // 1. Geolocation granted -> sends coordinates & renders nearest center details including missing hours handling
    const geoSpy = vi
      .spyOn(locationService, 'requestBrowserGeolocation')
      .mockResolvedValueOnce({
        status: 'granted',
        coords: { lat: 13.0827, lng: 80.2707 },
      })
      .mockResolvedValueOnce({
        status: 'denied',
        errorMessage:
          'Location permission was denied. Please enter your city, district, or PIN code.',
      });

    const askSpy = vi
      .spyOn(chatbotService, 'askQuestion')
      .mockResolvedValueOnce({
        answer: 'Closest verified center to your location:',
        language: 'en',
        conversationId: 'conv-geo-1',
        locationStatus: 'coordinates_matched',
        nearbyCenters: [
          {
            id: 'cnt-near-1',
            name: 'Aadhaar Seva Kendra - Anna Nagar',
            type: 'aadhaar',
            address: '12 Second Avenue',
            city: 'Chennai',
            state: 'Tamil Nadu',
            pincode: '600040',
            lat: 13.085,
            lng: 80.2101,
            phone: null,
            openingHours: null,
            workingDays: null,
            servicesOffered: ['Aadhaar Enrolment'],
            distanceKm: 4.2,
          },
        ],
        suggestedActions: [{ label: 'Open Interactive Centers Map', action: '/centers' }],
      })
      .mockResolvedValueOnce({
        answer: 'Verified center in Madurai:',
        language: 'en',
        conversationId: 'conv-geo-1',
        locationStatus: 'manual_query_matched',
        nearbyCenters: [
          {
            id: 'cnt-mad-1',
            name: 'Meenakshi e-Sevai Kendra',
            type: 'eseva',
            address: 'Madurai Corporation',
            city: 'Madurai',
            state: 'Tamil Nadu',
            pincode: '625002',
            lat: 9.9252,
            lng: 78.1198,
            phone: '+91 452 253 1122',
            openingHours: '09:30 AM - 05:30 PM',
            workingDays: 'Monday to Saturday',
            servicesOffered: ['Birth Certificate'],
          },
        ],
      });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ChatWindow />
      </MemoryRouter>
    );

    await user.click(
      screen.getByRole('button', { name: 'Find nearby government service centers.' })
    );

    await waitFor(() => {
      expect(geoSpy).toHaveBeenCalledTimes(1);
      expect(askSpy).toHaveBeenCalledWith(
        'Find nearby government service centers.',
        'en',
        null,
        { latitude: 13.0827, longitude: 80.2707, radiusKm: 50 }
      );
      expect(screen.getByText('Aadhaar Seva Kendra - Anna Nagar')).toBeInTheDocument();
      expect(screen.getByText('4.2 km away')).toBeInTheDocument();
      expect(screen.getByText('Operating hours not verified')).toBeInTheDocument();
    });

    // 2. Denied geolocation -> prompts manual city/PIN fallback without New Delhi
    await user.click(
      screen.getByRole('button', { name: 'Find nearby government service centers.' })
    );

    await waitFor(() => {
      expect(screen.getByText(/Location permission was denied/i)).toBeInTheDocument();
      expect(screen.getByLabelText('Manual city, district, or PIN code')).toBeInTheDocument();
    });
    expect(screen.queryByText(/New Delhi/i)).not.toBeInTheDocument();

    await user.type(screen.getByLabelText('Manual city, district, or PIN code'), 'Madurai');
    await user.click(screen.getByRole('button', { name: /Search Location/i }));

    await waitFor(() => {
      expect(askSpy).toHaveBeenLastCalledWith(
        'Find government service centers near Madurai',
        'en',
        'conv-geo-1',
        { locationQuery: 'Madurai' }
      );
      expect(screen.getByText('Meenakshi e-Sevai Kendra')).toBeInTheDocument();
    });
  });
});


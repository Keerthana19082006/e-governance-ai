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
      expect(askSpy).toHaveBeenNthCalledWith(2, 'And fee?', 'en', 'conv_abc123');
    });
  });
});


export type UserRole = 'citizen' | 'admin';

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  authProvider?: string;
  avatarUrl?: string | null;
  phone?: string | null;
  state?: string | null;
  isActive?: boolean;
  savedServiceIds: string[];
  lastLoginAt?: string | null;
  createdAt: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

export type ServiceCategory =
  | 'identity'
  | 'certificates'
  | 'welfare'
  | 'transport'
  | 'business'
  | 'education';

export interface ApplicationStep {
  stepNumber: number;
  title: string;
  description: string;
}

export interface FAQ {
  question: string;
  answer: string;
}

export interface GovernmentService {
  id: string;
  title: string;
  code: string;
  category: ServiceCategory;
  shortDescription: string;
  fullDescription: string;
  eligibility: string[];
  requiredDocuments: string[];
  requiredDocumentsCount: number;
  processingTime: string;
  fee: string;
  officialPortalUrl: string;
  officialPortalName: string;
  iconName: string;
  steps: ApplicationStep[];
  faqs: FAQ[];
  isPopular?: boolean;
  isActive?: boolean;
  createdAt?: string;
  updatedAt?: string;
}

export interface DocumentItem {
  id: string;
  name: string;
  category: 'identity' | 'address' | 'dob' | 'income' | 'business' | 'other';
  description: string;
  acceptableProofs: string[];
  instructions: string;
  services: string[];
  serviceIds?: string[];
  isActive?: boolean;
  createdAt?: string;
  updatedAt?: string;
}

export type CenterType = 'csc' | 'aadhaar' | 'passport' | 'taluk' | 'eseva';

export interface ServiceCenter {
  id: string;
  name: string;
  type: CenterType;
  address: string;
  city: string;
  district?: string | null;
  state: string;
  pincode: string;
  lat: number;
  lng: number;
  phone?: string | null;
  email?: string | null;
  openingHours?: string | null;
  workingDays?: string | null;
  servicesOffered: string[];
  isActive?: boolean;
  distanceKm?: number | null;
  createdAt?: string;
  updatedAt?: string;
}

export interface SuggestedAction {
  label: string;
  link?: string;
  action?: string;
}

export type ChatLocationStatus =
  | 'coordinates_matched'
  | 'coordinates_no_nearby'
  | 'manual_query_matched'
  | 'manual_query_no_match'
  | 'location_required';

export interface ChatMessage {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  timestamp: string;
  isError?: boolean;
  suggestedActions?: SuggestedAction[];
  sources?: Array<{ title?: string; url?: string; portal?: string }>;
  nearbyCenters?: ServiceCenter[];
  locationStatus?: ChatLocationStatus | null;
  requiresManualLocation?: boolean;
}

export interface AdminStats {
  totalUsers: number;
  totalServices: number;
  totalDocuments: number;
  totalCenters: number;
  totalQueries: number;
  resolutionRate: number;
  queriesByMonth: {
    month: string;
    queries: number;
    resolved: number;
  }[];
  servicesByCategory: {
    name: string;
    value: number;
  }[];
  centersByType: {
    name: string;
    count: number;
  }[];
}

export interface AuditLog {
  id: string;
  adminId?: string | null;
  adminEmail: string;
  action: string;
  entityType: string;
  entityId?: string | null;
  details: Record<string, unknown>;
  ipAddress?: string | null;
  createdAt: string;
}

export type SupportedLanguage = 'en' | 'ta' | 'te' | 'hi';

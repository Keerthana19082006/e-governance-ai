import { createContext, useContext } from 'react';
import { AuthState, User } from '../types';

export interface AuthActionResult {
  success: boolean;
  user?: User;
  error?: string;
  requiresEmailVerification?: boolean;
}

export interface ProfileUpdatePayload {
  name?: string;
  phone?: string;
  state?: string;
  password?: string;
}

export interface AuthContextType extends AuthState {
  isSupabaseEnabled: boolean;
  login: (email: string, password: string) => Promise<AuthActionResult>;
  register: (
    name: string,
    email: string,
    password: string,
    state?: string,
    phone?: string
  ) => Promise<AuthActionResult>;
  signInWithGoogle: () => Promise<void>;
  completeOAuthCallback: () => Promise<AuthActionResult>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<User | null>;
  updateProfile: (payload: ProfileUpdatePayload) => Promise<User>;
  toggleSaveService: (serviceId: string) => Promise<boolean>;
  isServiceSaved: (serviceId: string) => boolean;
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};


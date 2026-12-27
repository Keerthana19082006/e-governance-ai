import React, { createContext, useContext, useState, useEffect } from 'react';
import { User, AuthState, UserRole } from '../types';

interface AuthContextType extends AuthState {
  login: (email: string, role?: UserRole) => Promise<boolean>;
  register: (name: string, email: string, role?: UserRole) => Promise<boolean>;
  logout: () => void;
  toggleSaveService: (serviceId: string) => void;
  isServiceSaved: (serviceId: string) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const DEMO_CITIZEN: User = {
  id: 'usr-citizen-01',
  name: 'Ananya Sharma',
  email: 'citizen@egov.gov.in',
  role: 'citizen',
  phone: '+91 98765 43210',
  state: 'Tamil Nadu',
  savedServiceIds: ['pan-card', 'passport'],
  createdAt: '2026-01-15T10:00:00Z',
};

const DEMO_ADMIN: User = {
  id: 'usr-admin-01',
  name: 'Rajesh Ramanathan (IAS)',
  email: 'admin@egov.gov.in',
  role: 'admin',
  phone: '+91 94440 12345',
  state: 'National Portal Admin',
  savedServiceIds: [],
  createdAt: '2025-06-01T09:00:00Z',
};

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    try {
      const storedToken = localStorage.getItem('egov_auth_token');
      const storedUser = localStorage.getItem('egov_user');
      if (storedToken && storedUser) {
        setToken(storedToken);
        setUser(JSON.parse(storedUser));
      }
    } catch (e) {
      console.error('Failed to parse cached session', e);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const login = async (email: string, requestedRole: UserRole = 'citizen'): Promise<boolean> => {
    setIsLoading(true);
    try {
      // Simulate network / auth handshake
      await new Promise((resolve) => setTimeout(resolve, 600));

      const isAdmin = email.toLowerCase().includes('admin') || requestedRole === 'admin';
      const authenticatedUser: User = isAdmin ? { ...DEMO_ADMIN, email } : { ...DEMO_CITIZEN, email };
      const generatedToken = `jwt_${isAdmin ? 'admin' : 'citizen'}_${Date.now()}`;

      setUser(authenticatedUser);
      setToken(generatedToken);
      localStorage.setItem('egov_auth_token', generatedToken);
      localStorage.setItem('egov_user', JSON.stringify(authenticatedUser));
      return true;
    } catch {
      return false;
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (name: string, email: string, role: UserRole = 'citizen'): Promise<boolean> => {
    setIsLoading(true);
    try {
      await new Promise((resolve) => setTimeout(resolve, 600));
      const newUser: User = {
        id: `usr_${Date.now()}`,
        name,
        email,
        role,
        savedServiceIds: [],
        createdAt: new Date().toISOString(),
      };
      const generatedToken = `jwt_${role}_${Date.now()}`;

      setUser(newUser);
      setToken(generatedToken);
      localStorage.setItem('egov_auth_token', generatedToken);
      localStorage.setItem('egov_user', JSON.stringify(newUser));
      return true;
    } catch {
      return false;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('egov_auth_token');
    localStorage.removeItem('egov_user');
  };

  const toggleSaveService = (serviceId: string) => {
    if (!user) return;
    const isSaved = user.savedServiceIds.includes(serviceId);
    const updatedIds = isSaved
      ? user.savedServiceIds.filter((id) => id !== serviceId)
      : [...user.savedServiceIds, serviceId];

    const updatedUser = { ...user, savedServiceIds: updatedIds };
    setUser(updatedUser);
    localStorage.setItem('egov_user', JSON.stringify(updatedUser));
  };

  const isServiceSaved = (serviceId: string): boolean => {
    return user ? user.savedServiceIds.includes(serviceId) : false;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user && !!token,
        isLoading,
        login,
        register,
        logout,
        toggleSaveService,
        isServiceSaved,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

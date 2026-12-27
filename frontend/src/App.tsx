import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import MainLayout from './layouts/MainLayout';
import AdminLayout from './layouts/AdminLayout';

// Public Citizen Pages
import HomePage from './pages/Home/HomePage';
import ServicesPage from './pages/Services/ServicesPage';
import ServiceDetailPage from './pages/Services/ServiceDetailPage';
import DocumentChecklistPage from './pages/Documents/DocumentChecklistPage';
import NearbyCentersPage from './pages/Centers/NearbyCentersPage';
import ChatbotPage from './pages/Chatbot/ChatbotPage';

// Auth Pages
import LoginPage from './pages/Auth/LoginPage';
import RegisterPage from './pages/Auth/RegisterPage';
import ForgotPasswordPage from './pages/Auth/ForgotPasswordPage';
import ProfilePage from './pages/Auth/ProfilePage';
import AuthCallbackPage from './pages/Auth/AuthCallbackPage';

// Admin Pages
import AdminDashboardPage from './pages/Admin/AdminDashboardPage';
import AdminServicesPage from './pages/Admin/AdminServicesPage';
import AdminDocumentsPage from './pages/Admin/AdminDocumentsPage';
import AdminCentersPage from './pages/Admin/AdminCentersPage';
import AdminUsersPage from './pages/Admin/AdminUsersPage';
import AdminLogsPage from './pages/Admin/AdminLogsPage';

import ProtectedRoute from './components/ProtectedRoute';

export const App: React.FC = () => {
  return (
    <Routes>
      {/* Citizen Public & Protected Routes under MainLayout */}
      <Route path="/" element={<MainLayout />}>
        <Route index element={<HomePage />} />
        <Route path="services" element={<ServicesPage />} />
        <Route path="services/:id" element={<ServiceDetailPage />} />
        <Route path="documents" element={<DocumentChecklistPage />} />
        <Route path="centers" element={<NearbyCentersPage />} />
        <Route path="chatbot" element={<ChatbotPage />} />

        {/* Authentication Routes */}
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="forgot-password" element={<ForgotPasswordPage />} />
        <Route path="auth/callback" element={<AuthCallbackPage />} />

        {/* Citizen Protected Profile */}
        <Route
          path="profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Admin Protected Dashboard under AdminLayout */}
      <Route
        path="/admin"
        element={
          <ProtectedRoute requiredRole="admin">
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<AdminDashboardPage />} />
        <Route path="services" element={<AdminServicesPage />} />
        <Route path="documents" element={<AdminDocumentsPage />} />
        <Route path="centers" element={<AdminCentersPage />} />
        <Route path="users" element={<AdminUsersPage />} />
        <Route path="logs" element={<AdminLogsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default App;

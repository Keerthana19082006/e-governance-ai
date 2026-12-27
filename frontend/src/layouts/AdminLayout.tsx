import React from 'react';
import { Outlet } from 'react-router-dom';
import AdminSidebar from '../components/AdminSidebar';

export const AdminLayout: React.FC = () => {
  return (
    <div className="min-h-screen flex bg-slate-100 dark:bg-navy-950 text-navy-900 dark:text-slate-100">
      <AdminSidebar />
      <main className="flex-1 p-6 lg:p-10 overflow-y-auto max-h-screen">
        <div className="max-w-6xl mx-auto">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default AdminLayout;

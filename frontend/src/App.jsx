import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import ChatPage from './pages/ChatPage';
import SymptomsPage from './pages/SymptomsPage';
import ReportsPage from './pages/ReportsPage';
import AppointmentsPage from './pages/AppointmentsPage';
import AppointmentHistoryPage from './pages/AppointmentHistoryPage';
import EducationPage from './pages/EducationPage';
import ProfilePage from './pages/ProfilePage';
import MonitoringPage from './pages/MonitoringPage';
import AdminPage from './pages/AdminPage';

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#f4f8fc]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 rounded-full border-4 border-clinical-200 border-t-clinical-600 animate-spin" />
          <p className="text-sm font-medium text-slate-600">Loading CarePilot AI...</p>
        </div>
      </div>
    );
  }
  return user ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const { user } = useAuth();

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route path="/register" element={user ? <Navigate to="/" replace /> : <RegisterPage />} />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="symptoms" element={<SymptomsPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="appointments" element={<AppointmentsPage />} />
        <Route path="appointments/history" element={<AppointmentHistoryPage />} />
        <Route path="education" element={<EducationPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="monitoring" element={<MonitoringPage />} />
        <Route path="admin" element={<AdminPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

import React, { useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  LayoutDashboard,
  MessageSquareHeart,
  Stethoscope,
  FileText,
  CalendarPlus,
  History,
  BookOpen,
  UserCircle,
  Cpu,
  ShieldCheck,
  LogOut,
  Menu,
  X,
  PhoneCall,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const navGroups = [
  {
    label: 'Patient Portal',
    items: [
      { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
      { to: '/chat', label: 'AI Healthcare Chat', icon: MessageSquareHeart },
      { to: '/symptoms', label: 'Symptom Checker', icon: Stethoscope },
      { to: '/reports', label: 'Medical Reports', icon: FileText },
    ],
  },
  {
    label: 'Care & Wellness',
    items: [
      { to: '/appointments', label: 'Book Appointment', icon: CalendarPlus, end: true },
      { to: '/appointments/history', label: 'Appointment History', icon: History },
      { to: '/education', label: 'Health Education', icon: BookOpen },
      { to: '/profile', label: 'My Profile', icon: UserCircle },
    ],
  },
  {
    label: 'AI Operations',
    items: [
      { to: '/monitoring', label: 'Agent Monitoring', icon: Cpu },
      { to: '/admin', label: 'Admin Dashboard', icon: ShieldCheck, adminOnly: true },
    ],
  },
];

const pageTitles = {
  '/': 'Patient Dashboard',
  '/chat': 'AI Healthcare Chatbot',
  '/symptoms': 'Symptom Information Checker',
  '/reports': 'Medical Report Analysis',
  '/appointments': 'Doctor Appointment Booking',
  '/appointments/history': 'Appointment History',
  '/education': 'Health Education Centre',
  '/profile': 'Patient Profile Management',
  '/monitoring': 'Multi-Agent Monitoring Dashboard',
  '/admin': 'Admin Dashboard',
};

export default function Layout() {
  const { user, logout, systemMode, isAdmin } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const title = pageTitles[location.pathname] || 'CarePilot AI';

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-white border-r border-slate-200/80">
      {/* Brand */}
      <div className="flex items-center justify-between px-5 py-5 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-clinical-500 to-clinical-800 text-white flex items-center justify-center shadow-md">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-base font-extrabold tracking-tight text-slate-900 leading-none">
              CarePilot <span className="text-clinical-600">AI</span>
            </h1>
            <p className="text-[11px] font-medium text-slate-500 mt-1">Multi-Agent Healthcare</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-slate-500 hover:bg-slate-100"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Nav links */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {navGroups.map((group) => (
          <div key={group.label}>
            <p className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {group.label}
            </p>
            <div className="space-y-1">
              {group.items
                .filter((item) => !item.adminOnly || isAdmin)
                .map(({ to, label, icon: Icon, end }) => (
                  <NavLink
                    key={to}
                    to={to}
                    end={end}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                        isActive
                          ? 'bg-clinical-600 text-white shadow-sm shadow-clinical-600/20'
                          : 'text-slate-600 hover:bg-clinical-50 hover:text-clinical-700'
                      }`
                    }
                  >
                    <Icon className="w-[18px] h-[18px] shrink-0" />
                    <span className="truncate">{label}</span>
                  </NavLink>
                ))}
            </div>
          </div>
        ))}
      </nav>

      {/* Emergency quick card */}
      <div className="p-3 border-t border-slate-100 space-y-2.5">
        <a
          href="tel:112"
          className="flex items-center gap-2.5 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 hover:bg-red-100 transition"
        >
          <div className="w-8 h-8 rounded-lg bg-red-600 text-white flex items-center justify-center shrink-0">
            <PhoneCall className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-extrabold leading-tight">Emergency (India)</p>
            <p className="text-[11px] font-semibold text-red-600">Call 112 · Ambulance 108</p>
          </div>
        </a>

        {/* User summary */}
        <div className="flex items-center gap-2.5 p-2.5 rounded-xl bg-slate-50 border border-slate-200/70">
          <div className="w-9 h-9 rounded-full bg-clinical-100 text-clinical-700 font-bold text-xs flex items-center justify-center shrink-0">
            {(user?.full_name || 'U')
              .split(' ')
              .map((s) => s[0])
              .join('')
              .slice(0, 2)
              .toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs font-bold text-slate-900 truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-500 capitalize truncate">{user?.role || 'patient'}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            title="Sign out"
            className="p-1.5 rounded-lg text-slate-500 hover:text-red-600 hover:bg-red-50 transition"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#f4f8fc]">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile sidebar drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full z-10 shadow-2xl">
            <SidebarContent />
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 bg-white/90 backdrop-blur border-b border-slate-200/80 px-4 lg:px-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h2 className="text-base sm:text-lg font-bold text-slate-900 truncate">{title}</h2>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <span
              className={`hidden sm:inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${
                systemMode === 'gemini_live'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-amber-50 text-amber-800 border-amber-200'
              }`}
              title={
                systemMode === 'gemini_live'
                  ? 'Connected to live Google Gemini API'
                  : 'Running in labeled Demo Mode (set GOOGLE_API_KEY in .env for live Gemini)'
              }
            >
              <Sparkles className="w-3.5 h-3.5" />
              {systemMode === 'gemini_live' ? 'Gemini Live' : 'Demo Mode'}
            </span>
            <a
              href="tel:112"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-red-600 text-white text-xs font-bold hover:bg-red-700 transition shadow-sm"
            >
              <PhoneCall className="w-3.5 h-3.5" />
              <span>112</span>
            </a>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 p-4 lg:p-8 max-w-[1440px] w-full mx-auto animate-fade-in">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

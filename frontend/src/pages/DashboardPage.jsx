import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  CalendarCheck,
  FileText,
  MessageSquareHeart,
  Stethoscope,
  Cpu,
  PhoneCall,
  ArrowRight,
  AlertTriangle,
  Sparkles,
  BookOpen,
  HeartPulse,
  Send,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [quickPrompt, setQuickPrompt] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get('/api/dashboard/summary');
        setSummary(res.data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const handleQuickAsk = (e) => {
    e.preventDefault();
    if (!quickPrompt.trim()) return;
    navigate(`/chat?q=${encodeURIComponent(quickPrompt.trim())}`);
  };

  if (loading) {
    return (
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="card h-28 animate-pulse bg-slate-100" />
        ))}
      </div>
    );
  }

  const kpis = summary?.kpis || {};
  const nextAppt = summary?.next_appointment;
  const latestReport = summary?.latest_report;

  const statCards = [
    {
      label: 'Upcoming Appointments',
      value: kpis.upcoming_appointments ?? 0,
      sub: `${kpis.total_appointments ?? 0} total bookings`,
      icon: CalendarCheck,
      color: 'bg-clinical-50 text-clinical-600',
      to: '/appointments/history',
    },
    {
      label: 'Medical Reports',
      value: kpis.medical_reports ?? 0,
      sub: latestReport ? `${latestReport.abnormal_count} flagged values` : 'Upload PDF to analyze',
      icon: FileText,
      color: 'bg-blue-50 text-blue-600',
      to: '/reports',
    },
    {
      label: 'AI Consultations',
      value: kpis.ai_conversations ?? 0,
      sub: `${kpis.agent_executions ?? 0} agent tasks run`,
      icon: MessageSquareHeart,
      color: 'bg-cyan-50 text-cyan-600',
      to: '/chat',
    },
    {
      label: 'Health Profile BMI',
      value: kpis.bmi ?? '—',
      sub: kpis.bmi_category || `Blood Group: ${kpis.blood_group || 'Not set'}`,
      icon: HeartPulse,
      color: 'bg-emerald-50 text-emerald-600',
      to: '/profile',
    },
  ];

  const quickActions = [
    { label: 'AI Chatbot', desc: 'Talk to 6 agents', icon: MessageSquareHeart, to: '/chat', bg: 'bg-clinical-600' },
    { label: 'Symptom Check', desc: 'Non-diagnostic info', icon: Stethoscope, to: '/symptoms', bg: 'bg-sky-600' },
    { label: 'Analyze Report', desc: 'Upload lab PDF', icon: FileText, to: '/reports', bg: 'bg-blue-600' },
    { label: 'Book Doctor', desc: 'View live slots', icon: CalendarCheck, to: '/appointments', bg: 'bg-indigo-600' },
    { label: 'Health Education', desc: 'Diet & lifestyle', icon: BookOpen, to: '/education', bg: 'bg-cyan-600' },
    { label: 'Agent Monitor', desc: 'Live LangGraph stats', icon: Cpu, to: '/monitoring', bg: 'bg-slate-800' },
  ];

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Hero Banner */}
      <div className="rounded-3xl bg-gradient-to-r from-clinical-700 via-clinical-600 to-sky-500 p-6 md:p-8 text-white shadow-elevated relative overflow-hidden">
        <div className="absolute -right-12 -top-12 w-56 h-56 rounded-full bg-white/10 blur-2xl" />
        <div className="relative flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-xl">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-white/15 border border-white/25 px-3 py-1 rounded-full mb-3">
              <Sparkles className="w-3.5 h-3.5" />
              {summary?.is_demo_mode
                ? 'Demo Mode Active · Simulated AI clearly labeled'
                : 'Google Gemini Live Connected'}
            </span>
            <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight">
              Hello, {user?.full_name?.split(' ')[0] || 'Patient'}!
            </h1>
            <p className="text-sky-100 text-sm md:text-base mt-1.5">
              Six specialized LangGraph AI agents are online to assist with symptom guidance, lab report
              summaries, appointment scheduling, and preventive wellness.
            </p>
          </div>

          <form onSubmit={handleQuickAsk} className="w-full lg:w-[400px] shrink-0">
            <div className="flex items-center bg-white rounded-2xl p-1.5 shadow-lg">
              <input
                type="text"
                value={quickPrompt}
                onChange={(e) => setQuickPrompt(e.target.value)}
                placeholder="Ask the AI healthcare agents..."
                className="flex-1 bg-transparent px-3 py-2 text-sm text-slate-800 placeholder:text-slate-400 focus:outline-none"
              />
              <button type="submit" className="btn-primary rounded-xl px-4 py-2 shrink-0">
                <Send className="w-4 h-4" />
                Ask
              </button>
            </div>
            <p className="text-[11px] text-sky-100/90 mt-2 px-1">
              Emergencies in India? Call <strong>112</strong> or <strong>108</strong> immediately — do not wait for AI.
            </p>
          </form>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {statCards.map(({ label, value, sub, icon: Icon, color, to }) => (
          <Link key={label} to={to} className="card card-hover p-5 flex items-start justify-between gap-4">
            <div>
              <p className="text-xs font-semibold text-slate-500">{label}</p>
              <p className="text-3xl font-extrabold text-slate-900 mt-1.5">{value}</p>
              <p className="text-xs text-slate-500 mt-1">{sub}</p>
            </div>
            <div className={`w-11 h-11 rounded-2xl flex items-center justify-center shrink-0 ${color}`}>
              <Icon className="w-5 h-5" />
            </div>
          </Link>
        ))}
      </div>

      {/* Quick Actions */}
      <div>
        <h3 className="text-sm font-bold text-slate-700 mb-3">Quick Actions</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {quickActions.map(({ label, desc, icon: Icon, to, bg }) => (
            <Link
              key={label}
              to={to}
              className="card card-hover p-4 flex flex-col items-start gap-2.5 group"
            >
              <div
                className={`w-9 h-9 rounded-xl ${bg} text-white flex items-center justify-center shadow-sm group-hover:scale-105 transition-transform`}
              >
                <Icon className="w-4 h-4" />
              </div>
              <div>
                <p className="text-xs font-bold text-slate-900">{label}</p>
                <p className="text-[11px] text-slate-500">{desc}</p>
              </div>
            </Link>
          ))}
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Activity Chart */}
        <div className="lg:col-span-2 card p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-base font-bold text-slate-900">Multi-Agent Activity (Last 7 Days)</h3>
              <p className="text-xs text-slate-500">Tasks executed across all 6 LangGraph agents</p>
            </div>
            <Link to="/monitoring" className="text-xs font-semibold text-clinical-600 hover:underline flex items-center gap-1">
              Full Monitor <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary?.activity_series || []}>
                <defs>
                  <linearGradient id="agentGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0284c7" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#0284c7" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#64748b' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748b' }} />
                <Tooltip
                  contentStyle={{
                    borderRadius: '12px',
                    border: '1px solid #e2e8f0',
                    boxShadow: '0 4px 12px rgba(0,0,0,0.06)',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="tasks"
                  name="Agent Tasks"
                  stroke="#0284c7"
                  strokeWidth={2.5}
                  fill="url(#agentGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Right Side Widgets */}
        <div className="space-y-5">
          {/* Next Appointment */}
          <div className="card p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">Next Appointment</h3>
              <Link to="/appointments" className="text-xs font-semibold text-clinical-600 hover:underline">
                Manage
              </Link>
            </div>
            {nextAppt ? (
              <div className="p-4 rounded-xl bg-clinical-50/70 border border-clinical-100 space-y-1.5">
                <span className="badge bg-clinical-600 text-white capitalize">{nextAppt.status}</span>
                <p className="text-sm font-bold text-slate-900 pt-1">{nextAppt.doctor_name}</p>
                <p className="text-xs text-clinical-700 font-medium">{nextAppt.specialization}</p>
                <p className="text-xs text-slate-600">
                  {nextAppt.date} · <strong>{nextAppt.time}</strong>
                </p>
                <p className="text-[11px] text-slate-500">{nextAppt.branch}</p>
              </div>
            ) : (
              <div className="p-4 rounded-xl bg-slate-50 border border-dashed border-slate-200 text-center">
                <p className="text-xs text-slate-500 mb-2">No upcoming appointments booked.</p>
                <Link to="/appointments" className="btn-primary text-xs py-2 px-3">
                  Book Doctor Now
                </Link>
              </div>
            )}
          </div>

          {/* Latest Medical Report */}
          <div className="card p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">Latest Lab Report</h3>
              <Link to="/reports" className="text-xs font-semibold text-clinical-600 hover:underline">
                View All
              </Link>
            </div>
            {latestReport ? (
              <div className="space-y-2.5">
                <p className="text-xs font-bold text-slate-800 truncate">{latestReport.filename}</p>
                <p className="text-[11px] text-slate-500">{latestReport.report_type}</p>
                <div className="flex items-center gap-2">
                  <span className="badge bg-emerald-50 text-emerald-700 border border-emerald-200">
                    {latestReport.total_markers} parsed
                  </span>
                  {latestReport.abnormal_count > 0 && (
                    <span className="badge bg-amber-50 text-amber-800 border border-amber-200">
                      <AlertTriangle className="w-3 h-3" /> {latestReport.abnormal_count} flagged
                    </span>
                  )}
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Upload a PDF medical report for instant analysis.</p>
            )}
          </div>

          {/* Emergency Card */}
          <div className="rounded-2xl bg-red-50 border border-red-200 p-5">
            <div className="flex items-center gap-2 text-red-800 font-bold text-sm mb-1">
              <PhoneCall className="w-4 h-4 text-red-600" />
              Emergency Assistance (India)
            </div>
            <p className="text-xs text-red-700 leading-relaxed mb-3">
              For chest pain, severe breathing trouble, stroke signs, or severe bleeding, never rely on AI.
            </p>
            <a href="tel:112" className="btn-danger w-full py-2 text-xs">
              Call National Emergency 112
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}

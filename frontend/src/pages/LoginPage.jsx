import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, ShieldCheck, Cpu, PhoneCall, Eye, EyeOff, ArrowRight, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../services/api';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      navigate(user.role === 'admin' ? '/admin' : '/');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (demoEmail, demoPass) => {
    setEmail(demoEmail);
    setPassword(demoPass);
    setError('');
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-[#f4f8fc]">
      {/* Left Hero Panel */}
      <div className="hidden lg:flex flex-col justify-between p-12 bg-gradient-to-br from-clinical-700 via-clinical-800 to-navy-950 text-white relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-clinical-400/15 blur-3xl" />
        <div className="absolute -left-20 bottom-10 w-80 h-80 rounded-full bg-sky-300/10 blur-3xl" />

        <div className="relative flex items-center gap-3">
          <div className="w-11 h-11 rounded-2xl bg-white/15 backdrop-blur border border-white/20 flex items-center justify-center">
            <Activity className="w-6 h-6 text-sky-200" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold tracking-tight">CarePilot AI</h1>
            <p className="text-xs text-sky-200/80">Multi-Agent Healthcare Assistance System</p>
          </div>
        </div>

        <div className="relative space-y-6 max-w-lg">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/20 text-xs font-semibold text-sky-100">
            <Cpu className="w-3.5 h-3.5" /> Powered by LangGraph · 6 Specialized AI Agents
          </span>
          <h2 className="text-4xl font-extrabold leading-tight tracking-tight">
            Intelligent, Safe & Coordinated Healthcare Assistance.
          </h2>
          <p className="text-sky-100/85 text-base leading-relaxed">
            Seamless collaboration between Patient Interaction, Symptom Information, PDF Medical Report Analysis,
            Appointment Management, Health Education, and Supervisor Safety Agents.
          </p>

          <div className="grid grid-cols-2 gap-4 pt-2">
            {[
              { icon: ShieldCheck, title: 'Safety Validated', desc: 'Non-diagnostic guardrails & JWT security' },
              { icon: PhoneCall, title: 'Instant 112 Alerts', desc: 'Zero-latency India emergency detection' },
            ].map((item) => (
              <div key={item.title} className="p-4 rounded-2xl bg-white/10 backdrop-blur border border-white/15">
                <item.icon className="w-5 h-5 text-sky-300 mb-2" />
                <p className="font-bold text-sm">{item.title}</p>
                <p className="text-xs text-sky-100/75 mt-0.5">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <p className="relative text-xs text-sky-200/70">
          Academic Demonstration · Synthetic patient data only · For medical emergencies in India call 112.
        </p>
      </div>

      {/* Right Login Form */}
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6 animate-slide-up">
          <div className="lg:hidden flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-xl bg-clinical-600 text-white flex items-center justify-center">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-extrabold text-slate-900">CarePilot AI</h1>
              <p className="text-xs text-slate-500">Multi-Agent Healthcare Portal</p>
            </div>
          </div>

          <div className="card p-7 sm:p-8 space-y-6">
            <div>
              <h2 className="text-2xl font-extrabold text-slate-900">Welcome back</h2>
              <p className="text-sm text-slate-500 mt-1">Sign in to access your patient dashboard & AI agents.</p>
            </div>

            {error && (
              <div className="flex items-center gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email Address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Password</label>
                <div className="relative">
                  <input
                    type={showPw ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="input-field pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPw((s) => !s)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    aria-label="Toggle password visibility"
                  >
                    {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <button type="submit" disabled={loading} className="btn-primary w-full py-3">
                {loading ? 'Signing in...' : 'Sign In'}
                {!loading && <ArrowRight className="w-4 h-4" />}
              </button>
            </form>

            {/* Quick demo fills */}
            <div className="pt-4 border-t border-slate-100 space-y-2.5">
              <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400 text-center">
                Quick Demo Accounts (Synthetic Data)
              </p>
              <div className="grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => fillDemo('patient@healthai.demo', 'Patient@123')}
                  className="btn-secondary text-xs py-2"
                >
                  Fill Patient Demo
                </button>
                <button
                  type="button"
                  onClick={() => fillDemo('admin@healthai.demo', 'Admin@123')}
                  className="btn-secondary text-xs py-2"
                >
                  Fill Admin Demo
                </button>
              </div>
              <p className="text-[11px] text-center text-slate-500">
                Patient: <code className="text-clinical-700">patient@healthai.demo</code> /{' '}
                <code>Patient@123</code>
              </p>
            </div>

            <p className="text-sm text-center text-slate-600">
              New patient?{' '}
              <Link to="/register" className="font-semibold text-clinical-600 hover:text-clinical-700">
                Create an account
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

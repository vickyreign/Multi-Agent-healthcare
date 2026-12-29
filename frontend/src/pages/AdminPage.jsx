import React, { useEffect, useState } from 'react';
import {
  ShieldCheck,
  Users,
  CalendarCheck,
  FileText,
  AlertTriangle,
  UserPlus,
  CheckCircle2,
  X,
  AlertCircle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
} from 'recharts';
import api, { extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';

const COLORS = ['#0284c7', '#10b981', '#ef4444'];

export default function AdminPage() {
  const { isAdmin } = useAuth();
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  // Add Doctor Modal
  const [showAddDoc, setShowAddDoc] = useState(false);
  const [docForm, setDocForm] = useState({
    full_name: '',
    specialization: 'General Medicine',
    qualification: 'MBBS, MD',
    experience_years: 6,
    consultation_fee: 600,
    hospital_branch: 'CityCare Main Hospital, Indiranagar',
    bio: '',
  });

  const loadAll = async () => {
    if (!isAdmin) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const [ovRes, uRes, aRes] = await Promise.all([
        api.get('/api/admin/overview'),
        api.get('/api/admin/users'),
        api.get('/api/admin/appointments'),
      ]);
      setOverview(ovRes.data);
      setUsers(uRes.data || []);
      setAppointments(aRes.data || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [isAdmin]);

  if (!isAdmin) {
    return (
      <div className="card p-10 text-center space-y-3 max-w-lg mx-auto mt-10">
        <ShieldCheck className="w-12 h-12 text-amber-500 mx-auto" />
        <h3 className="text-lg font-bold text-slate-900">Administrator Access Required</h3>
        <p className="text-sm text-slate-500">
          This module is protected by role-based access control (RBAC). Sign in with the Admin demo account
          (<code>admin@healthai.demo</code> / <code>Admin@123</code>) to inspect system controls.
        </p>
      </div>
    );
  }

  const toggleUser = async (u) => {
    setError('');
    setNotice('');
    try {
      await api.put(`/api/admin/users/${u.id}/toggle-active`);
      setNotice(`Updated account status for ${u.full_name}.`);
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const completeAppointment = async (appt) => {
    try {
      await api.put(`/api/appointments/${appt.id}/complete`);
      setNotice(`Marked appointment #${appt.id} as completed.`);
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleAddDoctor = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/api/admin/doctors', {
        ...docForm,
        experience_years: Number(docForm.experience_years),
        consultation_fee: Number(docForm.consultation_fee),
      });
      setShowAddDoc(false);
      setNotice(`Added ${docForm.full_name} to the doctor directory.`);
      setDocForm({
        full_name: '',
        specialization: 'General Medicine',
        qualification: 'MBBS, MD',
        experience_years: 6,
        consultation_fee: 600,
        hospital_branch: 'CityCare Main Hospital, Indiranagar',
        bio: '',
      });
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const kpis = overview?.kpis || {};

  return (
    <div className="space-y-6 animate-slide-up">
      <div className="card p-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-navy-900 text-white flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-900">Hospital AI Administration</h3>
            <p className="text-xs text-slate-500">System-wide analytics, users, appointments & safety monitoring</p>
          </div>
        </div>
        <button type="button" onClick={() => setShowAddDoc(true)} className="btn-primary text-xs">
          <UserPlus className="w-4 h-4" /> Add Doctor
        </button>
      </div>

      {notice && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          <CheckCircle2 className="w-4 h-4" /> {notice}
        </div>
      )}
      {error && (
        <div className="flex items-center gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          <AlertCircle className="w-4 h-4" /> {error}
        </div>
      )}

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Users', value: kpis.total_users ?? 0, sub: `${kpis.active_users ?? 0} active`, icon: Users, bg: 'bg-clinical-50 text-clinical-600' },
          { label: 'Appointments', value: kpis.total_appointments ?? 0, sub: `${kpis.scheduled_appointments ?? 0} active`, icon: CalendarCheck, bg: 'bg-blue-50 text-blue-600' },
          { label: 'Reports Analyzed', value: kpis.total_reports ?? 0, sub: `${kpis.total_agent_logs ?? 0} agent logs`, icon: FileText, bg: 'bg-emerald-50 text-emerald-600' },
          { label: '112 Emergency Alerts', value: kpis.emergency_alerts ?? 0, sub: `${kpis.failed_agent_logs ?? 0} failed tasks`, icon: AlertTriangle, bg: 'bg-red-50 text-red-600' },
        ].map(({ label, value, sub, icon: Icon, bg }) => (
          <div key={label} className="card p-5 flex items-start justify-between">
            <div>
              <p className="text-xs font-semibold text-slate-500">{label}</p>
              <p className="text-3xl font-extrabold text-slate-900 mt-1">{value}</p>
              <p className="text-xs text-slate-500 mt-1">{sub}</p>
            </div>
            <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${bg}`}>
              <Icon className="w-5 h-5" />
            </div>
          </div>
        ))}
      </div>

      {/* Users & Chart */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card overflow-hidden">
          <div className="p-5 border-b border-slate-100">
            <h4 className="text-sm font-bold text-slate-900">Registered Users ({users.length})</h4>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                <tr>
                  <th className="py-3 px-4">Name</th>
                  <th className="py-3 px-4">Email</th>
                  <th className="py-3 px-4">Role</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-3 px-4 font-bold text-slate-800">{u.full_name}</td>
                    <td className="py-3 px-4 text-slate-600">{u.email}</td>
                    <td className="py-3 px-4">
                      <span className="badge bg-clinical-50 text-clinical-700 border border-clinical-100 capitalize">
                        {u.role}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`badge border ${
                          u.is_active
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-red-50 text-red-700 border-red-200'
                        }`}
                      >
                        {u.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      {u.role !== 'admin' && (
                        <button type="button" onClick={() => toggleUser(u)} className="btn-secondary text-[11px] py-1 px-2.5">
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card p-6">
          <h4 className="text-sm font-bold text-slate-900 mb-3">Appointment Status Mix</h4>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={overview?.appointment_status_chart || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="45%"
                  innerRadius={45}
                  outerRadius={72}
                  paddingAngle={4}
                >
                  {(overview?.appointment_status_chart || []).map((e, i) => (
                    <Cell key={e.name} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* All Appointments Table */}
      <div className="card overflow-hidden">
        <div className="p-5 border-b border-slate-100">
          <h4 className="text-sm font-bold text-slate-900">All System Appointments ({appointments.length})</h4>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
              <tr>
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Doctor</th>
                <th className="py-3 px-4">Slot</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="p-6 text-center text-slate-500">
                    Loading...
                  </td>
                </tr>
              ) : (
                appointments.map((a) => (
                  <tr key={a.id}>
                    <td className="py-3 px-4 font-mono font-bold">#{a.id}</td>
                    <td className="py-3 px-4 font-medium text-slate-800">{a.patient_name}</td>
                    <td className="py-3 px-4">
                      <p className="font-semibold text-slate-900">{a.doctor_name}</p>
                      <p className="text-[11px] text-slate-500">{a.doctor_specialization}</p>
                    </td>
                    <td className="py-3 px-4">
                      {a.appointment_date} · {a.appointment_time}
                    </td>
                    <td className="py-3 px-4 capitalize font-semibold">{a.status}</td>
                    <td className="py-3 px-4 text-right">
                      {(a.status === 'scheduled' || a.status === 'rescheduled') && (
                        <button
                          type="button"
                          onClick={() => completeAppointment(a)}
                          className="btn-secondary text-[11px] py-1 px-2.5 text-emerald-700"
                        >
                          Mark Completed
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Doctor Modal */}
      {showAddDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Add New Doctor</h3>
              <button type="button" onClick={() => setShowAddDoc(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleAddDoctor} className="space-y-3">
              <input
                required
                placeholder="Full Name (e.g., Dr. Arjun Patel)"
                value={docForm.full_name}
                onChange={(e) => setDocForm((p) => ({ ...p, full_name: e.target.value }))}
                className="input-field"
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Specialization"
                  value={docForm.specialization}
                  onChange={(e) => setDocForm((p) => ({ ...p, specialization: e.target.value }))}
                  className="input-field"
                />
                <input
                  required
                  placeholder="Qualification"
                  value={docForm.qualification}
                  onChange={(e) => setDocForm((p) => ({ ...p, qualification: e.target.value }))}
                  className="input-field"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="number"
                  min={0}
                  placeholder="Experience (yrs)"
                  value={docForm.experience_years}
                  onChange={(e) => setDocForm((p) => ({ ...p, experience_years: e.target.value }))}
                  className="input-field"
                />
                <input
                  type="number"
                  min={0}
                  placeholder="Fee (INR)"
                  value={docForm.consultation_fee}
                  onChange={(e) => setDocForm((p) => ({ ...p, consultation_fee: e.target.value }))}
                  className="input-field"
                />
              </div>
              <input
                required
                placeholder="Hospital Branch"
                value={docForm.hospital_branch}
                onChange={(e) => setDocForm((p) => ({ ...p, hospital_branch: e.target.value }))}
                className="input-field"
              />
              <textarea
                rows={2}
                placeholder="Short Bio"
                value={docForm.bio}
                onChange={(e) => setDocForm((p) => ({ ...p, bio: e.target.value }))}
                className="input-field resize-none"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowAddDoc(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Save Doctor
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { Save, KeyRound, CheckCircle2, AlertCircle, HeartPulse, ShieldAlert } from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function ProfilePage() {
  const { refreshUser } = useAuth();
  const [form, setForm] = useState({
    full_name: '',
    date_of_birth: '',
    gender: '',
    blood_group: '',
    phone: '',
    address: '',
    city: '',
    emergency_contact_name: '',
    emergency_contact_phone: '',
    allergies: '',
    chronic_conditions: '',
    current_medications: '',
    height_cm: '',
    weight_kg: '',
  });
  const [meta, setMeta] = useState({ email: '', bmi: null, bmi_category: null });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  // Change password
  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '' });
  const [pwMsg, setPwMsg] = useState('');
  const [pwErr, setPwErr] = useState('');

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get('/api/profile');
        const d = res.data;
        setForm({
          full_name: d.full_name || '',
          date_of_birth: d.date_of_birth || '',
          gender: d.gender || '',
          blood_group: d.blood_group || '',
          phone: d.phone || '',
          address: d.address || '',
          city: d.city || '',
          emergency_contact_name: d.emergency_contact_name || '',
          emergency_contact_phone: d.emergency_contact_phone || '',
          allergies: d.allergies || '',
          chronic_conditions: d.chronic_conditions || '',
          current_medications: d.current_medications || '',
          height_cm: d.height_cm ?? '',
          weight_kg: d.weight_kg ?? '',
        });
        setMeta({ email: d.email, bmi: d.bmi, bmi_category: d.bmi_category });
      } catch (e) {
        setErr(extractErrorMessage(e));
      }
    };
    load();
  }, []);

  const update = (k) => (e) => setForm((prev) => ({ ...prev, [k]: e.target.value }));

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMsg('');
    setErr('');
    try {
      const payload = {
        ...form,
        height_cm: form.height_cm ? Number(form.height_cm) : null,
        weight_kg: form.weight_kg ? Number(form.weight_kg) : null,
      };
      const res = await api.put('/api/profile', payload);
      setMeta({ email: res.data.email, bmi: res.data.bmi, bmi_category: res.data.bmi_category });
      await refreshUser();
      setMsg('Patient profile updated successfully.');
    } catch (e2) {
      setErr(extractErrorMessage(e2));
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwMsg('');
    setPwErr('');
    try {
      await api.post('/api/auth/change-password', pwForm);
      setPwForm({ current_password: '', new_password: '' });
      setPwMsg('Password changed successfully.');
    } catch (e2) {
      setPwErr(extractErrorMessage(e2));
    }
  };

  const liveBmi =
    form.height_cm && form.weight_kg && Number(form.height_cm) > 0
      ? (Number(form.weight_kg) / Math.pow(Number(form.height_cm) / 100, 2)).toFixed(1)
      : meta.bmi;

  return (
    <div className="grid lg:grid-cols-3 gap-6 animate-slide-up">
      {/* Main Profile Form */}
      <form onSubmit={handleSave} className="lg:col-span-2 card p-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-slate-100">
          <div>
            <h3 className="text-base font-bold text-slate-900">Personal & Medical Details</h3>
            <p className="text-xs text-slate-500">Account Email: {meta.email}</p>
          </div>
          {liveBmi && (
            <span className="badge bg-emerald-50 text-emerald-700 border border-emerald-200">
              <HeartPulse className="w-3.5 h-3.5" /> BMI: {liveBmi} {meta.bmi_category ? `(${meta.bmi_category})` : ''}
            </span>
          )}
        </div>

        {msg && (
          <div className="flex items-center gap-2 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs">
            <CheckCircle2 className="w-4 h-4" /> {msg}
          </div>
        )}
        {err && (
          <div className="flex items-center gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs">
            <AlertCircle className="w-4 h-4" /> {err}
          </div>
        )}

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
            <input value={form.full_name} onChange={update('full_name')} className="input-field" required />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
            <input value={form.phone} onChange={update('phone')} className="input-field" placeholder="+91 98765 43210" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Date of Birth</label>
            <input type="date" value={form.date_of_birth} onChange={update('date_of_birth')} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Gender</label>
            <select value={form.gender} onChange={update('gender')} className="input-field">
              <option value="">Select</option>
              <option value="Male">Male</option>
              <option value="Female">Female</option>
              <option value="Other">Other</option>
              <option value="Prefer not to say">Prefer not to say</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Blood Group</label>
            <select value={form.blood_group} onChange={update('blood_group')} className="input-field">
              <option value="">Select</option>
              {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((b) => (
                <option key={b} value={b}>
                  {b}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">City</label>
            <input value={form.city} onChange={update('city')} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Height (cm)</label>
            <input type="number" step="0.1" value={form.height_cm} onChange={update('height_cm')} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Weight (kg)</label>
            <input type="number" step="0.1" value={form.weight_kg} onChange={update('weight_kg')} className="input-field" />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Address</label>
            <input value={form.address} onChange={update('address')} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Emergency Contact Name</label>
            <input value={form.emergency_contact_name} onChange={update('emergency_contact_name')} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Emergency Contact Phone</label>
            <input value={form.emergency_contact_phone} onChange={update('emergency_contact_phone')} className="input-field" />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Known Allergies</label>
            <textarea rows={2} value={form.allergies} onChange={update('allergies')} className="input-field resize-none" />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Chronic Conditions</label>
            <textarea rows={2} value={form.chronic_conditions} onChange={update('chronic_conditions')} className="input-field resize-none" />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Current Medications / Supplements</label>
            <textarea rows={2} value={form.current_medications} onChange={update('current_medications')} className="input-field resize-none" />
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary px-6">
            <Save className="w-4 h-4" />
            {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </div>
      </form>

      {/* Right column: Security */}
      <div className="space-y-5">
        <form onSubmit={handlePasswordChange} className="card p-6 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <KeyRound className="w-4 h-4 text-clinical-600" />
            Change Password
          </div>
          {pwMsg && <p className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-2.5">{pwMsg}</p>}
          {pwErr && <p className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg p-2.5">{pwErr}</p>}
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Current Password</label>
            <input
              type="password"
              required
              value={pwForm.current_password}
              onChange={(e) => setPwForm((p) => ({ ...p, current_password: e.target.value }))}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={pwForm.new_password}
              onChange={(e) => setPwForm((p) => ({ ...p, new_password: e.target.value }))}
              className="input-field"
            />
          </div>
          <button type="submit" className="btn-secondary w-full">
            Update Password
          </button>
        </form>

        <div className="rounded-2xl bg-clinical-50 border border-clinical-200 p-5 space-y-2">
          <div className="flex items-center gap-2 text-xs font-bold text-clinical-900">
            <ShieldAlert className="w-4 h-4 text-clinical-600" /> Data Privacy Note
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Your health profile is protected by JWT authentication and bcrypt password hashing. For academic
            demonstrations, please use synthetic patient data only.
          </p>
        </div>
      </div>
    </div>
  );
}

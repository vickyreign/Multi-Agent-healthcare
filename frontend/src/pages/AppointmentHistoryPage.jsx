import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarPlus, RefreshCw, XCircle, CalendarClock, X, AlertCircle, CheckCircle2, Bot } from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';

const TABS = ['all', 'scheduled', 'rescheduled', 'completed', 'cancelled'];

export default function AppointmentHistoryPage() {
  const [appointments, setAppointments] = useState([]);
  const [tab, setTab] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  // Reschedule modal
  const [editing, setEditing] = useState(null);
  const [newDate, setNewDate] = useState('');
  const [newTime, setNewTime] = useState('');
  const [slots, setSlots] = useState([]);
  const [saving, setSaving] = useState(false);

  const loadAppointments = async (filter = tab) => {
    setLoading(true);
    try {
      const res = await api.get(`/api/appointments?status=${filter}`);
      setAppointments(res.data || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAppointments(tab);
  }, [tab]);

  useEffect(() => {
    const loadSlots = async () => {
      if (!editing || !newDate) return;
      try {
        const res = await api.get(`/api/doctors/${editing.doctor_id}/slots?date=${newDate}`);
        setSlots(res.data?.slots || []);
      } catch {
        setSlots([]);
      }
    };
    loadSlots();
  }, [editing, newDate]);

  const handleCancel = async (appt) => {
    if (!window.confirm(`Cancel appointment #${appt.id} with ${appt.doctor_name}?`)) return;
    setError('');
    setNotice('');
    try {
      await api.put(`/api/appointments/${appt.id}/cancel`);
      setNotice(`Appointment #${appt.id} has been cancelled.`);
      await loadAppointments(tab);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const openReschedule = (appt) => {
    setEditing(appt);
    setNewDate(appt.appointment_date);
    setNewTime(appt.appointment_time);
    setError('');
  };

  const confirmReschedule = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      await api.put(`/api/appointments/${editing.id}/reschedule`, {
        appointment_date: newDate,
        appointment_time: newTime,
      });
      setNotice(`Appointment #${editing.id} rescheduled to ${newDate} at ${newTime}.`);
      setEditing(null);
      await loadAppointments(tab);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const statusBadge = (status) => {
    const map = {
      scheduled: 'bg-clinical-50 text-clinical-700 border-clinical-200',
      rescheduled: 'bg-indigo-50 text-indigo-700 border-indigo-200',
      completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      cancelled: 'bg-red-50 text-red-700 border-red-200',
    };
    return map[status] || 'bg-slate-100 text-slate-700 border-slate-200';
  };

  return (
    <div className="space-y-5 animate-slide-up">
      <div className="card p-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {TABS.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTab(t)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-semibold capitalize border transition ${
                tab === t
                  ? 'bg-clinical-600 text-white border-clinical-600'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => loadAppointments(tab)} className="btn-secondary text-xs py-2">
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
          <Link to="/appointments" className="btn-primary text-xs py-2">
            <CalendarPlus className="w-3.5 h-3.5" /> Book New
          </Link>
        </div>
      </div>

      {notice && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" /> {notice}
        </div>
      )}
      {error && !editing && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading appointment history...</div>
        ) : appointments.length === 0 ? (
          <div className="p-10 text-center space-y-3">
            <p className="text-sm text-slate-500">No appointments found in this category.</p>
            <Link to="/appointments" className="btn-primary text-xs">
              Book an Appointment
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                <tr>
                  <th className="py-3 px-4">ID</th>
                  <th className="py-3 px-4">Doctor</th>
                  <th className="py-3 px-4">Date & Time</th>
                  <th className="py-3 px-4">Reason</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {appointments.map((a) => {
                  const canEdit = a.status === 'scheduled' || a.status === 'rescheduled';
                  return (
                    <tr key={a.id} className="hover:bg-slate-50/70">
                      <td className="py-3.5 px-4 font-mono font-bold text-slate-600">#{a.id}</td>
                      <td className="py-3.5 px-4">
                        <p className="font-bold text-slate-900 flex items-center gap-1.5">
                          {a.doctor_name}
                          {a.created_by_agent && (
                            <span title="Booked via AI Agent" className="text-clinical-600">
                              <Bot className="w-3.5 h-3.5" />
                            </span>
                          )}
                        </p>
                        <p className="text-[11px] text-clinical-700">{a.doctor_specialization}</p>
                        <p className="text-[11px] text-slate-400">{a.hospital_branch}</p>
                      </td>
                      <td className="py-3.5 px-4">
                        <p className="font-semibold text-slate-800">{a.appointment_date}</p>
                        <p className="text-[11px] text-slate-500">{a.appointment_time}</p>
                      </td>
                      <td className="py-3.5 px-4 max-w-[220px] truncate text-slate-600">{a.reason || '—'}</td>
                      <td className="py-3.5 px-4">
                        <span className={`badge border capitalize ${statusBadge(a.status)}`}>{a.status}</span>
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        {canEdit ? (
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={() => openReschedule(a)}
                              className="btn-secondary text-[11px] py-1 px-2.5"
                            >
                              <CalendarClock className="w-3.5 h-3.5" /> Reschedule
                            </button>
                            <button
                              type="button"
                              onClick={() => handleCancel(a)}
                              className="btn-secondary text-[11px] py-1 px-2.5 text-red-600 hover:bg-red-50 hover:border-red-200"
                            >
                              <XCircle className="w-3.5 h-3.5" /> Cancel
                            </button>
                          </div>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Reschedule Modal */}
      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-bold text-slate-900">Reschedule Appointment #{editing.id}</h3>
                <p className="text-xs text-slate-500">{editing.doctor_name}</p>
              </div>
              <button type="button" onClick={() => setEditing(null)} className="p-1 text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={confirmReschedule} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">New Date</label>
                <input
                  type="date"
                  required
                  min={new Date().toISOString().split('T')[0]}
                  value={newDate}
                  onChange={(e) => setNewDate(e.target.value)}
                  className="input-field"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-2">New Time Slot</label>
                <div className="grid grid-cols-3 gap-2">
                  {slots.map((s) => (
                    <button
                      key={s.time}
                      type="button"
                      disabled={!s.available && s.time !== editing.appointment_time}
                      onClick={() => setNewTime(s.time)}
                      className={`py-2 rounded-xl text-xs font-semibold border transition ${
                        newTime === s.time
                          ? 'bg-clinical-600 text-white border-clinical-600'
                          : s.available
                          ? 'bg-white border-slate-200 text-slate-700 hover:border-clinical-400'
                          : 'bg-slate-100 text-slate-400 border-slate-200 line-through cursor-not-allowed'
                      }`}
                    >
                      {s.time}
                    </button>
                  ))}
                </div>
              </div>
              {error && <p className="text-xs text-red-600">{error}</p>}
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setEditing(null)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={saving} className="btn-primary">
                  {saving ? 'Updating...' : 'Save New Slot'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CalendarPlus,
  Search,
  MapPin,
  Star,
  Clock,
  CheckCircle2,
  X,
  AlertCircle,
  History,
  IndianRupee,
} from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';

const SPECIALIZATIONS = [
  'All',
  'General Medicine',
  'Cardiology',
  'Dermatology',
  'Orthopedics',
  'Endocrinology',
  'Neurology',
  'Pediatrics',
  'Gynecology',
];

function getTomorrowIso() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  return d.toISOString().split('T')[0];
}

export default function AppointmentsPage() {
  const [doctors, setDoctors] = useState([]);
  const [spec, setSpec] = useState('All');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  // Booking modal state
  const [bookingDoc, setBookingDoc] = useState(null);
  const [date, setDate] = useState(getTomorrowIso());
  const [slots, setSlots] = useState([]);
  const [selectedSlot, setSelectedSlot] = useState('');
  const [reason, setReason] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const loadDoctors = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (spec !== 'All') params.append('specialization', spec);
      if (search.trim()) params.append('search', search.trim());
      const res = await api.get(`/api/doctors?${params.toString()}`);
      setDoctors(res.data || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDoctors();
  }, [spec]);

  useEffect(() => {
    const loadSlots = async () => {
      if (!bookingDoc || !date) return;
      try {
        const res = await api.get(`/api/doctors/${bookingDoc.id}/slots?date=${date}`);
        setSlots(res.data?.slots || []);
        const firstAvail = (res.data?.slots || []).find((s) => s.available);
        setSelectedSlot(firstAvail?.time || '');
      } catch (err) {
        setError(extractErrorMessage(err));
      }
    };
    loadSlots();
  }, [bookingDoc, date]);

  const openBooking = (doc) => {
    setBookingDoc(doc);
    setDate(getTomorrowIso());
    setReason('');
    setError('');
    setSuccessMsg('');
  };

  const confirmBooking = async (e) => {
    e.preventDefault();
    if (!selectedSlot) {
      setError('Please select an available time slot.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await api.post('/api/appointments', {
        doctor_id: bookingDoc.id,
        appointment_date: date,
        appointment_time: selectedSlot,
        reason: reason || 'General consultation',
      });
      setSuccessMsg(
        `Appointment #${res.data.id} confirmed with ${bookingDoc.full_name} on ${date} at ${selectedSlot}!`
      );
      setBookingDoc(null);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Header Controls */}
      <div className="card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-bold text-slate-900">Find & Book a Doctor</h3>
            <p className="text-xs text-slate-500">Real-time slot checking powered by Appointment Management Agent</p>
          </div>
          <Link to="/appointments/history" className="btn-secondary text-xs py-2">
            <History className="w-4 h-4" /> View Appointment History
          </Link>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadDoctors()}
              placeholder="Search by doctor name, specialization, or branch..."
              className="input-field pl-10"
            />
          </div>
          <button type="button" onClick={loadDoctors} className="btn-primary px-5">
            Search
          </button>
        </div>

        <div className="flex flex-wrap gap-2">
          {SPECIALIZATIONS.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setSpec(s)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition ${
                spec === s
                  ? 'bg-clinical-600 text-white border-clinical-600'
                  : 'bg-white text-slate-600 border-slate-200 hover:border-clinical-300'
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      {successMsg && (
        <div className="flex items-center justify-between gap-3 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
            <span>{successMsg}</span>
          </div>
          <Link to="/appointments/history" className="text-xs font-bold underline shrink-0">
            View History
          </Link>
        </div>
      )}

      {error && !bookingDoc && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {/* Doctor Cards */}
      {loading ? (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card h-56 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : doctors.length === 0 ? (
        <div className="card p-10 text-center text-sm text-slate-500">
          No doctors match your search criteria.
        </div>
      ) : (
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
          {doctors.map((doc) => (
            <div key={doc.id} className="card card-hover p-5 flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="flex items-start gap-3.5">
                  <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-clinical-500 to-clinical-700 text-white font-bold text-sm flex items-center justify-center shrink-0">
                    {doc.avatar_initials}
                  </div>
                  <div className="min-w-0 flex-1">
                    <h4 className="text-sm font-bold text-slate-900 truncate">{doc.full_name}</h4>
                    <p className="text-xs font-semibold text-clinical-600">{doc.specialization}</p>
                    <p className="text-[11px] text-slate-500 truncate">{doc.qualification}</p>
                  </div>
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200">
                    <Star className="w-3 h-3 fill-amber-400 text-amber-400" /> {doc.rating}
                  </span>
                </div>

                <p className="text-xs text-slate-600 leading-relaxed line-clamp-2">{doc.bio}</p>

                <div className="space-y-1.5 text-xs text-slate-600 pt-1">
                  <p className="flex items-center gap-2">
                    <MapPin className="w-3.5 h-3.5 text-clinical-500 shrink-0" />
                    <span className="truncate">{doc.hospital_branch}</span>
                  </p>
                  <p className="flex items-center gap-2">
                    <Clock className="w-3.5 h-3.5 text-clinical-500 shrink-0" />
                    <span>
                      {doc.experience_years} yrs exp · {(doc.available_days || []).join(', ')}
                    </span>
                  </p>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                <span className="inline-flex items-center text-sm font-extrabold text-slate-900">
                  <IndianRupee className="w-3.5 h-3.5" />
                  {doc.consultation_fee}
                  <span className="text-[11px] font-normal text-slate-500 ml-1">/ visit</span>
                </span>
                <button type="button" onClick={() => openBooking(doc)} className="btn-primary text-xs py-2 px-4">
                  <CalendarPlus className="w-3.5 h-3.5" /> Book Slot
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Booking Modal */}
      {bookingDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-5 animate-slide-up">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-lg font-extrabold text-slate-900">Book Appointment</h3>
                <p className="text-xs text-clinical-700 font-semibold">
                  {bookingDoc.full_name} · {bookingDoc.specialization}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setBookingDoc(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={confirmBooking} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Appointment Date</label>
                <input
                  type="date"
                  required
                  min={new Date().toISOString().split('T')[0]}
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-2">Available Time Slots</label>
                <div className="grid grid-cols-3 gap-2">
                  {slots.map((s) => (
                    <button
                      key={s.time}
                      type="button"
                      disabled={!s.available}
                      onClick={() => setSelectedSlot(s.time)}
                      className={`py-2 px-2 rounded-xl text-xs font-semibold border transition ${
                        !s.available
                          ? 'bg-slate-100 text-slate-400 border-slate-200 line-through cursor-not-allowed'
                          : selectedSlot === s.time
                          ? 'bg-clinical-600 text-white border-clinical-600 shadow-sm'
                          : 'bg-white text-slate-700 border-slate-200 hover:border-clinical-400'
                      }`}
                    >
                      {s.time}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Reason for Visit</label>
                <textarea
                  rows={2}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="e.g., Routine checkup, lab report review..."
                  className="input-field resize-none"
                />
              </div>

              {error && (
                <div className="p-2.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs">
                  {error}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setBookingDoc(null)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={submitting} className="btn-primary">
                  {submitting ? 'Confirming...' : 'Confirm Booking'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

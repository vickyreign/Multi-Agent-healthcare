import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Stethoscope, ShieldCheck, CalendarPlus, CheckCircle2, AlertCircle, RotateCcw } from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';
import EmergencyBanner from '../components/EmergencyBanner';
import MarkdownBlock from '../components/MarkdownBlock';
import AgentTracePanel from '../components/AgentTracePanel';
import { checkClientEmergency } from '../utils/emergencyCheck';

const COMMON_SYMPTOMS = [
  'Fever',
  'Headache',
  'Cough',
  'Cold / Runny Nose',
  'Sore Throat',
  'Fatigue / Weakness',
  'Stomach Discomfort',
  'Nausea',
  'Skin Rash',
  'Dizziness',
  'Joint / Back Pain',
  'Muscle Ache',
];

const DURATIONS = ['Less than 24 hours', '1–2 days', '3–5 days', '1–2 weeks', 'More than 2 weeks'];

export default function SymptomsPage() {
  const [selected, setSelected] = useState([]);
  const [customSymptom, setCustomSymptom] = useState('');
  const [duration, setDuration] = useState('1–2 days');
  const [severity, setSeverity] = useState('mild');
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [liveEmergency, setLiveEmergency] = useState(null);

  // Instant zero-latency emergency detection on custom symptom & notes
  useEffect(() => {
    const text = [...selected, customSymptom, notes].join(' ');
    setLiveEmergency(checkClientEmergency(text));
  }, [selected, customSymptom, notes]);

  const toggleSymptom = (s) => {
    setSelected((prev) => (prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]));
  };

  const addCustom = () => {
    const val = customSymptom.trim();
    if (val && !selected.includes(val)) {
      setSelected((prev) => [...prev, val]);
      setCustomSymptom('');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const list = [...selected];
    if (customSymptom.trim() && !list.includes(customSymptom.trim())) {
      list.push(customSymptom.trim());
    }
    if (list.length === 0) {
      setError('Please select or add at least one symptom.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/api/symptoms/check', {
        symptoms: list,
        duration,
        severity,
        additional_notes: notes || undefined,
      });
      setResult(res.data);
      if (res.data.emergency_triggered) {
        setLiveEmergency(res.data.emergency_info);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setSelected([]);
    setCustomSymptom('');
    setDuration('1–2 days');
    setSeverity('mild');
    setNotes('');
    setResult(null);
    setLiveEmergency(null);
    setError('');
  };

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Safety notice */}
      <div className="rounded-2xl bg-clinical-50 border border-clinical-200 p-4 flex items-start gap-3">
        <ShieldCheck className="w-5 h-5 text-clinical-600 shrink-0 mt-0.5" />
        <p className="text-xs sm:text-sm text-clinical-900">
          <strong>Strict Non-Diagnostic Policy:</strong> The Symptom Information Agent collects your symptoms and
          duration to share general educational health information and red-flag warnings. It{' '}
          <strong>never diagnoses conditions or prescribes medicines</strong>.
        </p>
      </div>

      {liveEmergency && <EmergencyBanner info={liveEmergency} />}

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Form */}
        <form onSubmit={handleSubmit} className="lg:col-span-5 card p-6 space-y-5 h-fit">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Stethoscope className="w-5 h-5 text-clinical-600" />
              Enter Symptom Details
            </h3>
            <button type="button" onClick={reset} className="text-xs font-semibold text-slate-500 hover:text-slate-800 flex items-center gap-1">
              <RotateCcw className="w-3.5 h-3.5" /> Reset
            </button>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-2">Common Symptoms</label>
            <div className="flex flex-wrap gap-2">
              {COMMON_SYMPTOMS.map((sym) => {
                const active = selected.includes(sym);
                return (
                  <button
                    key={sym}
                    type="button"
                    onClick={() => toggleSymptom(sym)}
                    className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition ${
                      active
                        ? 'bg-clinical-600 text-white border-clinical-600 shadow-sm'
                        : 'bg-white text-slate-600 border-slate-200 hover:border-clinical-300 hover:text-clinical-700'
                    }`}
                  >
                    {active && '✓ '}
                    {sym}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Add Another Symptom</label>
            <div className="flex gap-2">
              <input
                type="text"
                value={customSymptom}
                onChange={(e) => setCustomSymptom(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    addCustom();
                  }
                }}
                placeholder="e.g., eye strain, chest pain (triggers 112)"
                className="input-field flex-1"
              />
              <button type="button" onClick={addCustom} className="btn-secondary">
                Add
              </button>
            </div>
            {selected.length > 0 && (
              <p className="text-[11px] text-clinical-700 mt-1.5 font-medium">
                Selected ({selected.length}): {selected.join(', ')}
              </p>
            )}
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Duration</label>
              <select value={duration} onChange={(e) => setDuration(e.target.value)} className="input-field">
                {DURATIONS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Severity</label>
              <div className="grid grid-cols-3 gap-1.5">
                {['mild', 'moderate', 'severe'].map((sev) => (
                  <button
                    key={sev}
                    type="button"
                    onClick={() => setSeverity(sev)}
                    className={`py-2 rounded-xl text-xs font-semibold capitalize border transition ${
                      severity === sev
                        ? sev === 'severe'
                          ? 'bg-red-600 text-white border-red-600'
                          : sev === 'moderate'
                          ? 'bg-amber-500 text-white border-amber-500'
                          : 'bg-emerald-600 text-white border-emerald-600'
                        : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    {sev}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Additional Context (Optional)</label>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Any triggers, temperature readings, or allergies..."
              className="input-field resize-none"
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {error}
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full py-3">
            <Stethoscope className="w-4 h-4" />
            {loading ? 'Consulting Symptom Agent...' : 'Get General Health Information'}
          </button>
        </form>

        {/* Results */}
        <div className="lg:col-span-7 space-y-5">
          {!result ? (
            <div className="card p-10 text-center space-y-3">
              <div className="w-14 h-14 rounded-2xl bg-clinical-50 text-clinical-600 flex items-center justify-center mx-auto">
                <Stethoscope className="w-7 h-7" />
              </div>
              <h4 className="text-base font-bold text-slate-900">Ready to review your symptoms</h4>
              <p className="text-sm text-slate-500 max-w-md mx-auto">
                Select symptoms and duration on the left to receive safe, structured general health information
                checked by our Emergency Gate and Supervisor Safety Validator.
              </p>
            </div>
          ) : (
            <div className="card p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                  <h4 className="text-base font-bold text-slate-900">Symptom Information Result</h4>
                </div>
                <div className="flex items-center gap-2">
                  {result.is_demo_mode && (
                    <span className="badge bg-amber-50 text-amber-800 border border-amber-200">
                      Simulated · Demo Mode
                    </span>
                  )}
                  <Link to="/appointments" className="btn-secondary text-xs py-1.5 px-3">
                    <CalendarPlus className="w-3.5 h-3.5" /> Book Doctor
                  </Link>
                </div>
              </div>

              <MarkdownBlock content={result.response} />

              <AgentTracePanel
                trace={result.workflow_trace}
                totalMs={result.processing_time_ms}
                safetyNotes={result.safety_notes}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

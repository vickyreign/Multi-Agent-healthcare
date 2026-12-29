import React from 'react';
import { AlertTriangle, PhoneCall, ShieldAlert, X } from 'lucide-react';

export default function EmergencyBanner({ info, onDismiss, compact = false }) {
  if (!info) return null;

  return (
    <div
      role="alert"
      className="animate-fade-in rounded-2xl border-2 border-red-500 bg-red-50 p-4 md:p-5 shadow-lg text-red-950"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-xl bg-red-600 text-white flex items-center justify-center shrink-0 animate-pulse-soft">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <span className="text-xs font-extrabold uppercase tracking-wider bg-red-600 text-white px-2.5 py-0.5 rounded-full">
                Emergency Warning
              </span>
              {info.categories?.map((cat, idx) => (
                <span key={idx} className="text-xs font-semibold text-red-800 bg-red-100 px-2 py-0.5 rounded-full">
                  {cat}
                </span>
              ))}
            </div>
            <p className="text-sm font-medium text-red-900 leading-relaxed">{info.warning_summary}</p>
          </div>
        </div>
        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="text-red-500 hover:text-red-800 p-1 rounded-lg hover:bg-red-100 transition"
            aria-label="Dismiss emergency banner"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      <div className={`mt-4 flex flex-wrap gap-2.5 ${compact ? '' : 'items-center'}`}>
        <a
          href="tel:112"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-red-600 text-white font-bold text-sm hover:bg-red-700 shadow-sm transition"
        >
          <PhoneCall className="w-4 h-4" />
          Call India Emergency: 112
        </a>
        <a
          href="tel:108"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-red-300 text-red-700 font-bold text-sm hover:bg-red-100 transition"
        >
          <PhoneCall className="w-4 h-4" />
          Ambulance: 108
        </a>
        {info.helplines
          ?.filter((h) => h.number !== '112' && h.number !== '108')
          .map((h) => (
            <a
              key={h.number}
              href={`tel:${h.number}`}
              className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-white border border-red-300 text-red-700 font-semibold text-sm hover:bg-red-100 transition"
            >
              <PhoneCall className="w-4 h-4" />
              {h.name}: {h.number}
            </a>
          ))}
      </div>

      {!compact && info.disclaimer && (
        <div className="mt-3 flex items-center gap-2 text-xs text-red-800/90 border-t border-red-200 pt-2.5">
          <ShieldAlert className="w-4 h-4 shrink-0" />
          <span>{info.disclaimer}</span>
        </div>
      )}
    </div>
  );
}

import React from 'react';
import { CheckCircle2, AlertTriangle, Clock, Cpu, ArrowRight } from 'lucide-react';

export default function AgentTracePanel({ trace = [], totalMs, safetyNotes = [] }) {
  if (!trace || trace.length === 0) return null;

  return (
    <div className="rounded-xl border border-clinical-100 bg-clinical-50/50 p-3.5 mt-3">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center gap-1.5 text-xs font-bold text-clinical-900">
          <Cpu className="w-3.5 h-3.5 text-clinical-600" />
          LangGraph Multi-Agent Execution Trace
        </div>
        {typeof totalMs === 'number' && (
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-clinical-700 bg-white border border-clinical-200 px-2 py-0.5 rounded-full">
            <Clock className="w-3 h-3" />
            {totalMs.toFixed(1)} ms total
          </span>
        )}
      </div>

      <div className="space-y-1.5">
        {trace.map((step, i) => {
          const isWarn = step.status === 'warning';
          return (
            <div
              key={`${step.step}-${i}`}
              className="flex items-start gap-2.5 rounded-lg bg-white border border-slate-200/70 px-3 py-2 text-xs"
            >
              <span
                className={`mt-0.5 w-5 h-5 rounded-full flex items-center justify-center shrink-0 font-bold text-[10px] ${
                  isWarn ? 'bg-amber-100 text-amber-700' : 'bg-clinical-100 text-clinical-700'
                }`}
              >
                {step.step}
              </span>
              <div className="flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-bold text-slate-800">{step.agent}</span>
                  <ArrowRight className="w-3 h-3 text-slate-400" />
                  <span className="text-clinical-700 font-medium">{step.action}</span>
                  <span className="ml-auto text-[11px] text-slate-500 font-mono">
                    {Number(step.processing_time_ms || 0).toFixed(1)} ms
                  </span>
                </div>
                <p className="text-slate-600 mt-0.5 leading-snug">{step.summary}</p>
              </div>
              {isWarn ? (
                <AlertTriangle className="w-3.5 h-3.5 text-amber-500 shrink-0 mt-0.5" />
              ) : (
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0 mt-0.5" />
              )}
            </div>
          );
        })}
      </div>

      {safetyNotes && safetyNotes.length > 0 && (
        <div className="mt-2.5 pt-2 border-t border-clinical-100 flex flex-wrap gap-1.5">
          {safetyNotes.map((note, idx) => (
            <span
              key={idx}
              className="inline-flex items-center gap-1 text-[11px] bg-emerald-50 text-emerald-800 border border-emerald-200 px-2 py-0.5 rounded-full"
            >
              <CheckCircle2 className="w-3 h-3" />
              {note}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

import React, { useEffect, useState, useRef } from 'react';
import {
  FileText,
  UploadCloud,
  Download,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  BookOpen,
  AlertCircle,
  Eye,
  FileDown,
} from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';
import MarkdownBlock from '../components/MarkdownBlock';

export default function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [activeTab, setActiveTab] = useState('summary'); // summary | labs | terms | raw
  const fileRef = useRef(null);

  const loadReports = async (selectId = null) => {
    try {
      const res = await api.get('/api/reports');
      const list = res.data || [];
      setReports(list);
      if (selectId) {
        const match = list.find((r) => r.id === selectId);
        if (match) setSelected(match);
      } else if (list.length > 0 && !selected) {
        setSelected(list[0]);
      } else if (list.length === 0) {
        setSelected(null);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleUpload = async (file) => {
    if (!file) return;
    setError('');
    setSuccessMsg('');
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF (.pdf) medical reports are supported.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError('File size must be 10 MB or smaller.');
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    setUploading(true);
    try {
      const res = await api.post('/api/reports/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setSuccessMsg(`Successfully analyzed "${res.data.filename}" with Medical Report Analysis Agent!`);
      setSelected(res.data);
      setActiveTab('labs');
      await loadReports(res.data.id);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const handleDownload = async (report) => {
    try {
      const res = await api.get(`/api/reports/${report.id}/download`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = report.filename;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDelete = async (report) => {
    if (!window.confirm(`Delete "${report.filename}"?`)) return;
    try {
      await api.delete(`/api/reports/${report.id}`);
      setSelected(null);
      await loadReports();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDownloadSamplePdf = async () => {
    try {
      const res = await api.get('/api/reports/sample-pdf', { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = 'sample_lab_report_demo.pdf';
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const statusBadge = (status) => {
    if (status === 'HIGH') return 'bg-red-50 text-red-700 border-red-200';
    if (status === 'LOW') return 'bg-amber-50 text-amber-800 border-amber-200';
    return 'bg-emerald-50 text-emerald-700 border-emerald-200';
  };

  const calcBarPct = (item) => {
    const low = item.reference_low;
    const high = item.reference_high;
    const span = Math.max(high - low, 1);
    const minPlot = low - span * 0.4;
    const maxPlot = high + span * 0.4;
    const pct = ((item.value - minPlot) / (maxPlot - minPlot)) * 100;
    return Math.min(Math.max(pct, 3), 97);
  };

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Upload Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          const f = e.dataTransfer.files?.[0];
          if (f) handleUpload(f);
        }}
        className={`card p-6 md:p-8 border-2 border-dashed text-center transition ${
          dragOver ? 'border-clinical-500 bg-clinical-50' : 'border-clinical-200 bg-white'
        }`}
      >
        <input
          ref={fileRef}
          type="file"
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={(e) => handleUpload(e.target.files?.[0])}
        />
        <div className="w-12 h-12 rounded-2xl bg-clinical-100 text-clinical-600 flex items-center justify-center mx-auto mb-3">
          <UploadCloud className="w-6 h-6" />
        </div>
        <h3 className="text-base font-bold text-slate-900">Upload Medical Report (PDF)</h3>
        <p className="text-xs sm:text-sm text-slate-500 mt-1 max-w-lg mx-auto">
          Validated strictly for PDF magic bytes & size (max 10 MB). Extracted via <strong>PyPDF</strong> and
          analyzed against standard reference ranges.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-3 mt-4">
          <button
            type="button"
            disabled={uploading}
            onClick={() => fileRef.current?.click()}
            className="btn-primary"
          >
            <UploadCloud className="w-4 h-4" />
            {uploading ? 'Extracting & Analyzing PDF...' : 'Choose PDF File'}
          </button>
          <button type="button" onClick={handleDownloadSamplePdf} className="btn-secondary">
            <FileDown className="w-4 h-4" />
            Download Sample Lab PDF
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}
      {successMsg && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {successMsg}
        </div>
      )}

      {/* Main Split View */}
      <div className="grid lg:grid-cols-12 gap-6">
        {/* Report History List */}
        <div className="lg:col-span-4 card p-4 space-y-2 h-fit">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 px-2 pb-1">
            Uploaded Reports ({reports.length})
          </h4>
          {reports.length === 0 ? (
            <p className="text-xs text-slate-500 text-center py-6">No reports uploaded yet.</p>
          ) : (
            reports.map((r) => (
              <div
                key={r.id}
                onClick={() => setSelected(r)}
                className={`p-3.5 rounded-xl border cursor-pointer transition ${
                  selected?.id === r.id
                    ? 'bg-clinical-50 border-clinical-300 shadow-sm'
                    : 'bg-white border-slate-200 hover:bg-slate-50'
                }`}
              >
                <div className="flex items-start gap-2.5">
                  <FileText className="w-4 h-4 text-clinical-600 shrink-0 mt-0.5" />
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-bold text-slate-900 truncate">{r.filename}</p>
                    <p className="text-[11px] text-slate-500">{r.report_type}</p>
                    <div className="flex flex-wrap items-center gap-1.5 mt-2">
                      <span className="text-[10px] font-semibold bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full">
                        {r.lab_values?.length || 0} markers
                      </span>
                      {(r.abnormal_findings?.length || 0) > 0 && (
                        <span className="text-[10px] font-semibold bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
                          {r.abnormal_findings.length} flagged
                        </span>
                      )}
                      {r.is_demo_mode && (
                        <span className="text-[10px] font-semibold bg-amber-50 text-amber-700 px-2 py-0.5 rounded-full border border-amber-200">
                          Demo
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Selected Report Analysis */}
        <div className="lg:col-span-8">
          {!selected ? (
            <div className="card p-10 text-center text-sm text-slate-500">
              Select a report on the left or upload a PDF to view analysis.
            </div>
          ) : (
            <div className="card overflow-hidden">
              <div className="p-5 border-b border-slate-100 flex flex-wrap items-start justify-between gap-3 bg-white">
                <div className="min-w-0">
                  <h3 className="text-base font-bold text-slate-900 truncate">{selected.filename}</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {selected.report_type} · {selected.page_count} page(s) ·{' '}
                    {(selected.file_size_bytes / 1024).toFixed(1)} KB
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => handleDownload(selected)}
                    className="btn-secondary text-xs py-1.5 px-3"
                  >
                    <Download className="w-3.5 h-3.5" /> Download
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(selected)}
                    className="btn-secondary text-xs py-1.5 px-3 hover:text-red-600 hover:border-red-200 hover:bg-red-50"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </button>
                </div>
              </div>

              {/* Tabs */}
              <div className="px-5 pt-3 border-b border-slate-100 flex flex-wrap gap-1 bg-slate-50/70">
                {[
                  { id: 'summary', label: 'AI Summary' },
                  { id: 'labs', label: `Lab Values (${selected.lab_values?.length || 0})` },
                  { id: 'terms', label: `Terminology (${selected.terminology_explanations?.length || 0})` },
                  { id: 'raw', label: 'Extracted Text' },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`px-4 py-2 text-xs font-bold rounded-t-xl border-b-2 transition ${
                      activeTab === tab.id
                        ? 'bg-white text-clinical-700 border-clinical-600'
                        : 'text-slate-500 border-transparent hover:text-slate-800'
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              <div className="p-5 space-y-4">
                {activeTab === 'summary' && (
                  <div className="space-y-4">
                    {selected.abnormal_findings?.length > 0 && (
                      <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 space-y-2">
                        <div className="flex items-center gap-2 text-xs font-bold text-amber-900">
                          <AlertTriangle className="w-4 h-4 text-amber-600" />
                          {selected.abnormal_findings.length} Value(s) Outside Standard Reference Ranges
                        </div>
                        <ul className="space-y-1 text-xs text-amber-900">
                          {selected.abnormal_findings.map((a, i) => (
                            <li key={i}>
                              • <strong>{a.name}:</strong> {a.value} {a.unit} ({a.status}, ref: {a.reference_range})
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <MarkdownBlock content={selected.summary} />

                    {selected.recommendations?.length > 0 && (
                      <div className="rounded-xl bg-clinical-50/70 border border-clinical-100 p-4">
                        <p className="text-xs font-bold text-clinical-900 mb-2">Recommended Next Steps</p>
                        <ul className="space-y-1 text-xs text-slate-700 list-disc ml-4">
                          {selected.recommendations.map((rec, i) => (
                            <li key={i}>{rec}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}

                {activeTab === 'labs' && (
                  <div className="overflow-x-auto">
                    {selected.lab_values?.length ? (
                      <table className="w-full text-left border-collapse">
                        <thead>
                          <tr className="border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                            <th className="py-2.5 pr-3">Marker</th>
                            <th className="py-2.5 px-3">Result</th>
                            <th className="py-2.5 px-3">Reference Range</th>
                            <th className="py-2.5 px-3 w-36">Position</th>
                            <th className="py-2.5 pl-3">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 text-xs">
                          {selected.lab_values.map((lv, idx) => (
                            <tr key={idx} className="hover:bg-slate-50">
                              <td className="py-3 pr-3">
                                <p className="font-bold text-slate-800">{lv.name}</p>
                                <p className="text-[11px] text-slate-500">{lv.category}</p>
                              </td>
                              <td className="py-3 px-3 font-mono font-bold text-slate-900">
                                {lv.value} {lv.unit}
                              </td>
                              <td className="py-3 px-3 text-slate-600">{lv.reference_range}</td>
                              <td className="py-3 px-3">
                                <div className="relative h-2 bg-slate-200 rounded-full overflow-hidden">
                                  <div className="absolute inset-y-0 left-[22%] right-[22%] bg-emerald-200" />
                                  <div
                                    style={{ left: `${calcBarPct(lv)}%` }}
                                    className={`absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-2.5 h-2.5 rounded-full border border-white shadow ${
                                      lv.status === 'HIGH'
                                        ? 'bg-red-600'
                                        : lv.status === 'LOW'
                                        ? 'bg-amber-500'
                                        : 'bg-emerald-600'
                                    }`}
                                  />
                                </div>
                              </td>
                              <td className="py-3 pl-3">
                                <span className={`badge border ${statusBadge(lv.status)}`}>{lv.status}</span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    ) : (
                      <p className="text-xs text-slate-500 py-4 text-center">
                        No structured numeric lab values matched automatically. Check the Extracted Text tab.
                      </p>
                    )}
                  </div>
                )}

                {activeTab === 'terms' && (
                  <div className="grid sm:grid-cols-2 gap-3">
                    {selected.terminology_explanations?.map((t, i) => (
                      <div key={i} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80">
                        <div className="flex items-center gap-1.5 text-xs font-bold text-clinical-800 mb-1">
                          <BookOpen className="w-3.5 h-3.5 text-clinical-600" />
                          {t.term}
                        </div>
                        <p className="text-xs text-slate-600 leading-relaxed">{t.meaning}</p>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === 'raw' && (
                  <div className="space-y-2">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-slate-600">
                      <Eye className="w-3.5 h-3.5" /> Raw Text Extracted via PyPDF
                    </div>
                    <pre className="p-4 rounded-xl bg-slate-900 text-slate-100 text-xs font-mono whitespace-pre-wrap max-h-96 overflow-y-auto leading-relaxed">
                      {selected.extracted_text || 'No text content extracted.'}
                    </pre>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

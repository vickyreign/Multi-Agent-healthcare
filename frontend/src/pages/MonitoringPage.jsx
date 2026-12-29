import React, { useEffect, useState } from 'react';
import {
  Cpu,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  Activity,
  ArrowRight,
  ArrowDown,
  ShieldAlert,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts';
import api from '../services/api';

const PIE_COLORS = ['#10b981', '#f59e0b', '#ef4444'];

export default function MonitoringPage() {
  const [statusData, setStatusData] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [logs, setLogs] = useState([]);
  const [agentFilter, setAgentFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    try {
      const [stRes, mRes, lRes] = await Promise.all([
        api.get('/api/agents/status'),
        api.get('/api/agents/metrics'),
        api.get(
          `/api/agents/logs?limit=60&agent_name=${encodeURIComponent(agentFilter)}&status=${encodeURIComponent(
            statusFilter
          )}`
        ),
      ]);
      setStatusData(stRes.data);
      setMetrics(mRes.data);
      setLogs(lRes.data || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [agentFilter, statusFilter]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(loadAll, 6000);
    return () => clearInterval(id);
  }, [autoRefresh, agentFilter, statusFilter]);

  const summary = statusData?.summary || {};
  const agents = statusData?.agents || [];

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Header Controls */}
      <div className="card p-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-clinical-600 text-white flex items-center justify-center">
            <Cpu className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-900">Six-Agent LangGraph Telemetry</h3>
            <p className="text-xs text-slate-500">
              Live status, processing latency, task outcomes & orchestration workflow
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded border-slate-300 text-clinical-600 focus:ring-clinical-500"
            />
            Auto-refresh (6s)
          </label>
          <button type="button" onClick={loadAll} className="btn-secondary text-xs py-2">
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
          </button>
        </div>
      </div>

      {/* Summary KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          { label: 'Agents Online', value: `${summary.online_agents ?? 6} / 6`, color: 'text-emerald-600', icon: Activity },
          { label: 'Total Tasks', value: summary.total_executions ?? 0, color: 'text-clinical-700', icon: Cpu },
          { label: 'Successful', value: summary.successful_executions ?? 0, color: 'text-emerald-600', icon: CheckCircle2 },
          { label: 'Warnings / 112', value: summary.warning_executions ?? 0, color: 'text-amber-600', icon: AlertTriangle },
          { label: 'Avg Latency', value: `${summary.avg_processing_ms ?? 0} ms`, color: 'text-blue-700', icon: Clock },
        ].map(({ label, value, color, icon: Icon }) => (
          <div key={label} className="card p-4">
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-bold uppercase text-slate-500">{label}</p>
              <Icon className={`w-4 h-4 ${color}`} />
            </div>
            <p className={`text-2xl font-extrabold mt-2 ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Interactive Workflow Architecture Diagram */}
      <div className="card p-6">
        <h4 className="text-sm font-bold text-slate-900 mb-4">Agent Communication Workflow (LangGraph StateGraph)</h4>
        <div className="flex flex-col items-center gap-2.5 overflow-x-auto pb-2">
          <div className="flex flex-wrap items-center justify-center gap-2.5">
            <div className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold">Patient Query</div>
            <ArrowRight className="w-4 h-4 text-slate-400" />
            <div className="px-4 py-2 rounded-xl bg-red-50 border-2 border-red-400 text-red-800 text-xs font-bold flex items-center gap-1.5">
              <ShieldAlert className="w-4 h-4 text-red-600" /> Emergency Gate (Zero-LLM → 112)
            </div>
            <ArrowRight className="w-4 h-4 text-slate-400" />
            <div className="px-4 py-2 rounded-xl bg-clinical-50 border border-clinical-300 text-clinical-900 text-xs font-bold">
              Agent 1: Patient Interaction
            </div>
            <ArrowRight className="w-4 h-4 text-slate-400" />
            <div className="px-4 py-2 rounded-xl bg-navy-900 text-white text-xs font-bold shadow">
              Agent 6: Supervisor (Intent Router)
            </div>
          </div>

          <ArrowDown className="w-4 h-4 text-clinical-500" />

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 w-full max-w-4xl">
            {[
              { num: 'Agent 2', title: 'Symptom Information', sub: 'Non-diagnostic info & red flags' },
              { num: 'Agent 3', title: 'Medical Report Analysis', sub: 'PyPDF & reference ranges' },
              { num: 'Agent 4', title: 'Appointment Management', sub: 'Live SQLAlchemy booking' },
              { num: 'Agent 5', title: 'Health Education', sub: 'Diet, exercise & prevention' },
            ].map((node) => (
              <div
                key={node.num}
                className="p-3 rounded-xl bg-white border-2 border-clinical-200 text-center shadow-sm"
              >
                <span className="text-[10px] font-extrabold uppercase text-clinical-600">{node.num}</span>
                <p className="text-xs font-bold text-slate-900 mt-0.5">{node.title}</p>
                <p className="text-[11px] text-slate-500">{node.sub}</p>
              </div>
            ))}
          </div>

          <ArrowDown className="w-4 h-4 text-clinical-500" />

          <div className="flex flex-wrap items-center justify-center gap-2.5">
            <div className="px-4 py-2 rounded-xl bg-emerald-50 border border-emerald-300 text-emerald-900 text-xs font-bold flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" /> Agent 6: Safety Validation & Synthesis
            </div>
            <ArrowRight className="w-4 h-4 text-slate-400" />
            <div className="px-4 py-2 rounded-xl bg-clinical-600 text-white text-xs font-bold">
              Final Response → Patient Dashboard
            </div>
          </div>
        </div>
      </div>

      {/* Six Agent Cards */}
      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
        {agents.map((ag) => (
          <div key={ag.id} className="card p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h4 className="text-sm font-bold text-slate-900">{ag.name}</h4>
                <p className="text-xs font-medium text-clinical-600">{ag.role}</p>
              </div>
              <span className="badge bg-emerald-50 text-emerald-700 border border-emerald-200">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                {ag.status}
              </span>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed">{ag.description}</p>

            <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-100 text-[11px] text-slate-700">
              <span className="font-bold text-slate-500 uppercase text-[10px]">Last Task: </span>
              {ag.current_task}
            </div>

            <div className="grid grid-cols-4 gap-2 text-center pt-1">
              <div className="p-2 rounded-lg bg-clinical-50">
                <p className="text-xs font-extrabold text-clinical-800">{ag.total_tasks}</p>
                <p className="text-[10px] text-slate-500">Total</p>
              </div>
              <div className="p-2 rounded-lg bg-emerald-50">
                <p className="text-xs font-extrabold text-emerald-700">{ag.successful_tasks}</p>
                <p className="text-[10px] text-slate-500">OK</p>
              </div>
              <div className="p-2 rounded-lg bg-red-50">
                <p className="text-xs font-extrabold text-red-700">{ag.failed_tasks}</p>
                <p className="text-[10px] text-slate-500">Fail</p>
              </div>
              <div className="p-2 rounded-lg bg-blue-50">
                <p className="text-xs font-extrabold text-blue-700">{ag.avg_processing_ms}ms</p>
                <p className="text-[10px] text-slate-500">Avg</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card p-6">
          <h4 className="text-sm font-bold text-slate-900 mb-4">Average Processing Time by Agent (ms)</h4>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics?.agent_performance || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="agent" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0' }} />
                <Bar dataKey="avg_ms" name="Avg Latency (ms)" fill="#0284c7" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6">
          <h4 className="text-sm font-bold text-slate-900 mb-4">Task Outcome Breakdown</h4>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={metrics?.status_breakdown || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="45%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={4}
                >
                  {(metrics?.status_breakdown || []).map((entry, idx) => (
                    <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Execution History Log Table */}
      <div className="card overflow-hidden">
        <div className="p-5 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <h4 className="text-sm font-bold text-slate-900">Agent Execution History Logs</h4>
          <div className="flex flex-wrap gap-2">
            <select
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
              className="input-field py-1.5 w-auto text-xs"
            >
              <option value="all">All Agents</option>
              {agents.map((a) => (
                <option key={a.id} value={a.name}>
                  {a.name}
                </option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="input-field py-1.5 w-auto text-xs"
            >
              <option value="all">All Statuses</option>
              <option value="success">Success</option>
              <option value="warning">Warning / Safety</option>
              <option value="failed">Failed</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
              <tr>
                <th className="py-3 px-4">Agent</th>
                <th className="py-3 px-4">Task</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Latency</th>
                <th className="py-3 px-4">Mode</th>
                <th className="py-3 px-4">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-bold text-slate-800 whitespace-nowrap">{log.agent_name}</td>
                  <td className="py-3 px-4">
                    <p className="text-slate-800 font-medium">{log.task_description}</p>
                    {log.output_summary && <p className="text-[11px] text-slate-500 truncate max-w-md">{log.output_summary}</p>}
                  </td>
                  <td className="py-3 px-4">
                    <span
                      className={`badge border ${
                        log.status === 'success'
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                          : log.status === 'warning'
                          ? 'bg-amber-50 text-amber-800 border-amber-200'
                          : 'bg-red-50 text-red-700 border-red-200'
                      }`}
                    >
                      {log.status === 'success' ? (
                        <CheckCircle2 className="w-3 h-3" />
                      ) : log.status === 'warning' ? (
                        <AlertTriangle className="w-3 h-3" />
                      ) : (
                        <XCircle className="w-3 h-3" />
                      )}
                      {log.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-700">{log.processing_time_ms.toFixed(1)} ms</td>
                  <td className="py-3 px-4">
                    <span className="text-[11px] text-slate-600">{log.is_demo_mode ? 'Demo' : 'Live'}</span>
                  </td>
                  <td className="py-3 px-4 text-slate-500 whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

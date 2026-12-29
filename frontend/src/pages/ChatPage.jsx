import React, { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Send,
  Plus,
  Trash2,
  Cpu,
  User,
  Bot,
  Sparkles,
  MessageSquare,
  ChevronDown,
  ChevronUp,
  AlertCircle,
} from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';
import EmergencyBanner from '../components/EmergencyBanner';
import AgentTracePanel from '../components/AgentTracePanel';
import MarkdownBlock from '../components/MarkdownBlock';
import { checkClientEmergency } from '../utils/emergencyCheck';

const QUICK_PROMPTS = [
  'I have a mild fever and headache for 2 days. What general information should I know?',
  'Explain my latest uploaded blood report and highlight abnormal values.',
  'List available doctors and help me book an appointment with a Cardiologist tomorrow at 10:30 AM.',
  'Give me balanced nutrition and daily exercise tips for better energy.',
  'I am having severe chest pain and difficulty breathing',
];

export default function ChatPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [instantEmergency, setInstantEmergency] = useState(null);
  const [expandedTrace, setExpandedTrace] = useState({});
  const endRef = useRef(null);
  const initialQueryHandled = useRef(false);

  const loadSessions = async (selectFirst = false) => {
    try {
      const res = await api.get('/api/chat/sessions');
      setSessions(res.data || []);
      if (selectFirst && res.data?.length > 0 && !activeSessionId) {
        setActiveSessionId(res.data[0].session_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadHistory = async (sid) => {
    if (!sid) {
      setMessages([]);
      return;
    }
    try {
      const res = await api.get(`/api/chat/history?session_id=${encodeURIComponent(sid)}`);
      setMessages(res.data || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  useEffect(() => {
    const q = searchParams.get('q');
    loadSessions(!q);
  }, []);

  useEffect(() => {
    if (activeSessionId) loadHistory(activeSessionId);
  }, [activeSessionId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  // Handle query passed from Dashboard quick ask
  useEffect(() => {
    const q = searchParams.get('q');
    if (q && !initialQueryHandled.current) {
      initialQueryHandled.current = true;
      setSearchParams({});
      sendMessage(q, null);
    }
  }, [searchParams]);

  // Instant zero-latency client-side emergency scan while typing!
  useEffect(() => {
    const em = checkClientEmergency(input);
    setInstantEmergency(em);
  }, [input]);

  const sendMessage = async (textOverride, sessionOverride) => {
    const text = (textOverride ?? input).trim();
    if (!text || sending) return;

    setError('');
    setInput('');
    const preAlert = checkClientEmergency(text);
    if (preAlert) setInstantEmergency(preAlert);

    const tempUserMsg = {
      id: `tmp-${Date.now()}`,
      role: 'user',
      content: text,
      emergency_triggered: Boolean(preAlert),
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    setSending(true);

    try {
      const sidToSend = sessionOverride !== undefined ? sessionOverride : activeSessionId;
      const res = await api.post('/api/chat', {
        message: text,
        session_id: sidToSend || undefined,
      });
      const data = res.data;
      if (activeSessionId !== data.session_id) {
        setActiveSessionId(data.session_id);
      }
      const assistantMsg = {
        id: data.assistant_message_id,
        role: 'assistant',
        content: data.response,
        intent: data.intent,
        active_agents: data.active_agents,
        emergency_triggered: data.emergency_triggered,
        emergency_info: data.emergency_info,
        safety_validated: data.safety_validated,
        safety_notes: data.safety_notes,
        is_demo_mode: data.is_demo_mode,
        processing_time_ms: data.processing_time_ms,
        workflow_trace: data.workflow_trace,
        created_at: data.created_at,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      setExpandedTrace((prev) => ({ ...prev, [assistantMsg.id]: true }));
      if (data.emergency_triggered && data.emergency_info) {
        setInstantEmergency(data.emergency_info);
      }
      await loadSessions(false);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setInstantEmergency(null);
    setError('');
  };

  const handleDeleteSession = async (sid, e) => {
    e.stopPropagation();
    try {
      await api.delete(`/api/chat/history/${encodeURIComponent(sid)}`);
      if (activeSessionId === sid) handleNewChat();
      await loadSessions(false);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const toggleTrace = (id) => setExpandedTrace((prev) => ({ ...prev, [id]: !prev[id] }));

  return (
    <div className="grid lg:grid-cols-[260px_1fr] gap-5 h-[calc(100vh-8.5rem)] min-h-[580px]">
      {/* Sessions Sidebar */}
      <aside className="card p-3 flex flex-col overflow-hidden">
        <button type="button" onClick={handleNewChat} className="btn-primary w-full mb-3">
          <Plus className="w-4 h-4" /> New Consultation
        </button>
        <p className="px-2 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
          Conversations
        </p>
        <div className="flex-1 overflow-y-auto space-y-1">
          {sessions.length === 0 ? (
            <p className="text-xs text-slate-400 px-2 py-4 text-center">No saved conversations yet.</p>
          ) : (
            sessions.map((s) => (
              <div
                key={s.session_id}
                onClick={() => setActiveSessionId(s.session_id)}
                className={`group flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl cursor-pointer text-xs transition ${
                  activeSessionId === s.session_id
                    ? 'bg-clinical-50 border border-clinical-200 text-clinical-900 font-semibold'
                    : 'hover:bg-slate-50 text-slate-600'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <MessageSquare className="w-3.5 h-3.5 shrink-0 text-clinical-500" />
                  <span className="truncate">{s.title}</span>
                </div>
                <button
                  type="button"
                  onClick={(e) => handleDeleteSession(s.session_id, e)}
                  className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-red-600 p-1 rounded"
                  title="Delete chat"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Panel */}
      <section className="card flex flex-col overflow-hidden">
        {/* Chat Header */}
        <div className="px-5 py-3.5 border-b border-slate-100 flex flex-wrap items-center justify-between gap-2 bg-white">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-clinical-500 to-clinical-700 text-white flex items-center justify-center">
              <Cpu className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">Multi-Agent Healthcare Orchestrator</h3>
              <p className="text-[11px] text-slate-500">
                Patient Interaction → Supervisor → Specialized Agents → Safety Validator
              </p>
            </div>
          </div>
          <span className="badge bg-emerald-50 text-emerald-700 border border-emerald-200">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" /> 6 Agents Online
          </span>
        </div>

        {/* Instant Emergency Banner (zero-latency!) */}
        {instantEmergency && (
          <div className="p-4 pb-0">
            <EmergencyBanner info={instantEmergency} onDismiss={() => setInstantEmergency(null)} compact />
          </div>
        )}

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-5 bg-[#f8fbff]">
          {messages.length === 0 && (
            <div className="max-w-2xl mx-auto text-center py-6 space-y-5">
              <div className="w-14 h-14 rounded-2xl bg-clinical-100 text-clinical-600 flex items-center justify-center mx-auto">
                <Sparkles className="w-7 h-7" />
              </div>
              <div>
                <h4 className="text-lg font-extrabold text-slate-900">How can our 6 AI agents help you?</h4>
                <p className="text-sm text-slate-500 mt-1">
                  Try asking about symptoms, your uploaded PDF report, booking a doctor, nutrition, or testing the emergency 112 safety gate.
                </p>
              </div>
              <div className="grid sm:grid-cols-2 gap-2.5 text-left">
                {QUICK_PROMPTS.map((p, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => sendMessage(p)}
                    className={`p-3 rounded-xl border text-xs font-medium transition hover:shadow-sm ${
                      i === 4
                        ? 'bg-red-50 border-red-200 text-red-800 hover:bg-red-100'
                        : 'bg-white border-slate-200 text-slate-700 hover:border-clinical-300 hover:bg-clinical-50'
                    }`}
                  >
                    {i === 4 ? 'Test Emergency 112 Gate: ' : ''}
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => {
            const isUser = msg.role === 'user';
            return (
              <div
                key={msg.id}
                className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'} animate-fade-in`}
              >
                {!isUser && (
                  <div className="w-8 h-8 rounded-xl bg-clinical-600 text-white flex items-center justify-center shrink-0 mt-0.5">
                    <Bot className="w-4 h-4" />
                  </div>
                )}

                <div className={`max-w-[88%] md:max-w-[78%] space-y-2 ${isUser ? 'items-end flex flex-col' : ''}`}>
                  <div
                    className={`rounded-2xl px-4 py-3 text-sm ${
                      isUser
                        ? 'bg-clinical-600 text-white rounded-br-sm shadow-sm'
                        : msg.emergency_triggered
                        ? 'bg-red-50 border-2 border-red-400 text-slate-900 rounded-bl-sm'
                        : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm shadow-card'
                    }`}
                  >
                    {isUser ? (
                      <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                    ) : (
                      <MarkdownBlock content={msg.content} />
                    )}
                  </div>

                  {/* Metadata pills & expandable LangGraph trace */}
                  {!isUser && (
                    <div className="w-full space-y-1.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {msg.is_demo_mode && (
                          <span className="badge bg-amber-50 text-amber-800 border border-amber-200">
                            Simulated · Demo Mode
                          </span>
                        )}
                        {msg.intent && (
                          <span className="badge bg-clinical-50 text-clinical-700 border border-clinical-200">
                            Intent: {msg.intent}
                          </span>
                        )}
                        {msg.active_agents?.map((ag) => (
                          <span
                            key={ag}
                            className="text-[11px] bg-white border border-slate-200 text-slate-600 px-2 py-0.5 rounded-full"
                          >
                            {ag.replace(' Agent', '')}
                          </span>
                        ))}
                        {msg.workflow_trace?.length > 0 && (
                          <button
                            type="button"
                            onClick={() => toggleTrace(msg.id)}
                            className="inline-flex items-center gap-1 text-[11px] font-semibold text-clinical-600 hover:text-clinical-800 px-2 py-0.5 rounded-full hover:bg-clinical-50"
                          >
                            Trace ({msg.workflow_trace.length} steps)
                            {expandedTrace[msg.id] ? (
                              <ChevronUp className="w-3 h-3" />
                            ) : (
                              <ChevronDown className="w-3 h-3" />
                            )}
                          </button>
                        )}
                      </div>

                      {expandedTrace[msg.id] && msg.workflow_trace?.length > 0 && (
                        <AgentTracePanel
                          trace={msg.workflow_trace}
                          totalMs={msg.processing_time_ms}
                          safetyNotes={msg.safety_notes}
                        />
                      )}
                    </div>
                  )}
                </div>

                {isUser && (
                  <div className="w-8 h-8 rounded-xl bg-slate-200 text-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                    <User className="w-4 h-4" />
                  </div>
                )}
              </div>
            );
          })}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-clinical-600 text-white flex items-center justify-center">
                <Bot className="w-4 h-4" />
              </div>
              <div className="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-sm text-slate-600 flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-clinical-500 animate-bounce" />
                <span className="w-2 h-2 rounded-full bg-clinical-500 animate-bounce [animation-delay:0.15s]" />
                <span className="w-2 h-2 rounded-full bg-clinical-500 animate-bounce [animation-delay:0.3s]" />
                <span className="ml-1 text-xs">Coordinating LangGraph agents...</span>
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Input */}
        <div className="p-4 border-t border-slate-200 bg-white">
          {error && (
            <div className="mb-2 flex items-center gap-2 text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {error}
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="flex items-center gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about symptoms, lab reports, doctors, nutrition, or preventive health..."
              className="input-field flex-1 py-3"
              disabled={sending}
            />
            <button type="submit" disabled={sending || !input.trim()} className="btn-primary py-3 px-5">
              <Send className="w-4 h-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}

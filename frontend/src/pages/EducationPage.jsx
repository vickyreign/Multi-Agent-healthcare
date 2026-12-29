import React, { useEffect, useState } from 'react';
import {
  BookOpen,
  Search,
  Sparkles,
  Clock,
  CheckCircle2,
  X,
  Heart,
  Activity,
  Shield,
  Moon,
  Brain,
  Salad,
  Send,
} from 'lucide-react';
import api, { extractErrorMessage } from '../services/api';
import MarkdownBlock from '../components/MarkdownBlock';
import EmergencyBanner from '../components/EmergencyBanner';

const CATEGORIES = ['All', 'Nutrition', 'Exercise', 'Preventive Care', 'Sleep', 'Mental Wellness', 'Heart Health'];
const ICON_MAP = { salad: Salad, activity: Activity, shield: Shield, moon: Moon, brain: Brain, heart: Heart };

export default function EducationPage() {
  const [articles, setArticles] = useState([]);
  const [category, setCategory] = useState('All');
  const [search, setSearch] = useState('');
  const [reading, setReading] = useState(null);

  // Ask Health Education AI
  const [question, setQuestion] = useState('');
  const [asking, setAsking] = useState(false);
  const [aiAnswer, setAiAnswer] = useState(null);
  const [error, setError] = useState('');

  const loadArticles = async (cat = category, q = search) => {
    try {
      const params = new URLSearchParams();
      if (cat !== 'All') params.append('category', cat);
      if (q.trim()) params.append('search', q.trim());
      const res = await api.get(`/api/education/articles?${params.toString()}`);
      setArticles(res.data || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  useEffect(() => {
    loadArticles(category, search);
  }, [category]);

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!question.trim() || asking) return;
    setAsking(true);
    setError('');
    try {
      const res = await api.post('/api/education/ask', {
        question: question.trim(),
        category: category !== 'All' ? category : undefined,
      });
      setAiAnswer(res.data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="space-y-6 animate-slide-up">
      {/* Ask Health Education Agent Hero */}
      <div className="card p-6 bg-gradient-to-r from-cyan-700 to-clinical-700 text-white border-0 shadow-elevated">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-100 mb-2">
          <Sparkles className="w-4 h-4" /> Agent 5 · Health Education Agent
        </div>
        <h3 className="text-xl font-extrabold">Ask Anything About Nutrition, Fitness & Preventive Care</h3>
        <form onSubmit={handleAsk} className="mt-4 flex flex-col sm:flex-row gap-2.5 max-w-2xl">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g., How can I improve my sleep schedule and daily protein intake?"
            className="flex-1 px-4 py-2.5 rounded-xl bg-white text-slate-800 text-sm placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-300"
          />
          <button
            type="submit"
            disabled={asking}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-slate-900 text-white text-sm font-semibold hover:bg-slate-800 disabled:opacity-60 transition"
          >
            <Send className="w-4 h-4" />
            {asking ? 'Thinking...' : 'Ask Agent'}
          </button>
        </form>
      </div>

      {error && <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">{error}</div>}

      {aiAnswer && (
        <div className="card p-6 space-y-3 border-clinical-200">
          {aiAnswer.emergency_triggered && <EmergencyBanner info={aiAnswer.emergency_info} />}
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-100">
            <h4 className="text-sm font-bold text-clinical-900">AI Answer: “{aiAnswer.question}”</h4>
            <div className="flex items-center gap-2">
              {aiAnswer.is_demo_mode && (
                <span className="badge bg-amber-50 text-amber-800 border border-amber-200">Demo Mode</span>
              )}
              <button type="button" onClick={() => setAiAnswer(null)} className="text-xs text-slate-400 hover:text-slate-700">
                Close
              </button>
            </div>
          </div>
          <MarkdownBlock content={aiAnswer.response} />
        </div>
      )}

      {/* Filter & Search Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCategory(c)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition ${
                category === c
                  ? 'bg-clinical-600 text-white border-clinical-600'
                  : 'bg-white text-slate-600 border-slate-200 hover:border-clinical-300'
              }`}
            >
              {c}
            </button>
          ))}
        </div>

        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadArticles(category, search)}
            placeholder="Search health guides..."
            className="input-field pl-9 py-2"
          />
        </div>
      </div>

      {/* Article Cards */}
      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-5">
        {articles.map((art) => {
          const Icon = ICON_MAP[art.icon] || BookOpen;
          return (
            <div
              key={art.id}
              onClick={() => setReading(art)}
              className="card card-hover p-5 cursor-pointer flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="w-10 h-10 rounded-xl bg-clinical-50 text-clinical-600 flex items-center justify-center">
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="badge bg-clinical-50 text-clinical-700 border border-clinical-100">
                    {art.category}
                  </span>
                </div>
                <h4 className="text-base font-bold text-slate-900 leading-snug">{art.title}</h4>
                <p className="text-xs text-slate-600 leading-relaxed">{art.summary}</p>
              </div>
              <div className="flex items-center justify-between pt-3 border-t border-slate-100 text-xs">
                <span className="inline-flex items-center gap-1 text-slate-500">
                  <Clock className="w-3.5 h-3.5" /> {art.reading_time_min} min read
                </span>
                <span className="font-bold text-clinical-600">Read Guide →</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Article Reader Modal */}
      {reading && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
          <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 md:p-8 space-y-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="badge bg-clinical-50 text-clinical-700 border border-clinical-100 mb-2">
                  {reading.category} · {reading.reading_time_min} min read
                </span>
                <h3 className="text-xl font-extrabold text-slate-900">{reading.title}</h3>
              </div>
              <button
                type="button"
                onClick={() => setReading(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">{reading.content}</div>

            {reading.key_takeaways?.length > 0 && (
              <div className="rounded-xl bg-clinical-50 border border-clinical-100 p-4 space-y-2">
                <p className="text-xs font-bold uppercase tracking-wider text-clinical-800">Key Takeaways</p>
                <ul className="space-y-1.5">
                  {reading.key_takeaways.map((kt, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-xs text-slate-700">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                      <span>{kt}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex justify-end">
              <button type="button" onClick={() => setReading(null)} className="btn-primary">
                Done Reading
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

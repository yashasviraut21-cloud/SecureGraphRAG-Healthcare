import React, { useState } from 'react';
import { chatAPI } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  MessageSquareQuote,
  Send,
  Sparkles,
  ShieldCheck,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  FileText,
  Network,
  HelpCircle,
  Clock,
  Layers,
  Cpu
} from 'lucide-react';

const PRESET_QUERIES = [
  "What laboratory tests were included in the routine health review panel?",
  "What symptoms were recorded during the cardiology consultation?",
  "What medications are prescribed for diabetes and hypertension?",
  "What is the first-line pharmacotherapy according to clinical guidelines?",
  "Who is Synthetic Patient A and what records belong to them?"
];

export default function ChatPage() {
  const { user } = useAuth();
  const [query, setQuery] = useState('');
  const [accessPurpose, setAccessPurpose] = useState('RESEARCH');
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState([]);
  const [showEvidence, setShowEvidence] = useState({});

  const handleSend = async (textToSend) => {
    const q = textToSend || query;
    if (!q.trim() || loading) return;

    setLoading(true);
    setQuery('');

    const userMessage = {
      id: Date.now(),
      type: 'user',
      text: q,
      purpose: accessPurpose,
      timestamp: new Date()
    };

    setHistory(prev => [...prev, userMessage]);

    try {
      const res = await chatAPI.query(q, accessPurpose, 5, 2);
      const botResponse = {
        id: Date.now() + 1,
        type: 'bot',
        data: res.data,
        timestamp: new Date()
      };
      setHistory(prev => [...prev, botResponse]);
    } catch (err) {
      const errorResponse = {
        id: Date.now() + 1,
        type: 'error',
        text: err.response?.data?.detail || 'Query execution failed. Please verify the backend is running.',
        timestamp: new Date()
      };
      setHistory(prev => [...prev, errorResponse]);
    } finally {
      setLoading(false);
    }
  };

  const toggleEvidence = (msgId) => {
    setShowEvidence(prev => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-6 flex flex-col min-h-[calc(100vh-6rem)]">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">AI Healthcare Retrieval & Reasoning Chat</h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-bold bg-teal-50 text-teal-700 border border-teal-200">
              Adaptive APGR Active
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Privacy-preserving medical knowledge retrieval combining vector similarity, multi-hop graph traversal, and claim verification.
          </p>
        </div>

        {/* Access Purpose Selector (ABAC Policy Input) */}
        <div className="flex items-center gap-2 bg-white px-3 py-1.5 rounded-xl border border-slate-200 text-xs shadow-xs">
          <span className="text-slate-400 font-medium">Access Purpose:</span>
          <select
            value={accessPurpose}
            onChange={(e) => setAccessPurpose(e.target.value)}
            className="bg-transparent font-bold text-healthcare-700 outline-none cursor-pointer"
          >
            <option value="RESEARCH">RESEARCH (Anonymized / PII Masked)</option>
            <option value="TREATMENT">TREATMENT (Direct Patient Care)</option>
            <option value="AUDIT">AUDIT (Regulatory Compliance)</option>
          </select>
        </div>
      </div>

      {/* Preset Query Bubbles */}
      <div className="flex flex-wrap items-center gap-1.5 text-xs">
        <span className="text-slate-400 font-medium flex items-center gap-1 mr-1">
          <Sparkles className="w-3.5 h-3.5 text-amber-500" /> Example Queries:
        </span>
        {PRESET_QUERIES.map((pq, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(pq)}
            className="px-2.5 py-1 rounded-lg bg-white hover:bg-healthcare-50 border border-slate-200 text-slate-600 hover:text-healthcare-700 transition-colors text-[11px]"
          >
            {pq}
          </button>
        ))}
      </div>

      {/* Messages Conversation Stream */}
      <div className="flex-1 bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs overflow-y-auto space-y-6">
        {history.length === 0 ? (
          <div className="h-96 flex flex-col items-center justify-center text-center text-slate-400 space-y-3">
            <div className="w-14 h-14 rounded-2xl bg-healthcare-50 text-healthcare-600 flex items-center justify-center">
              <MessageSquareQuote className="w-7 h-7" />
            </div>
            <div>
              <p className="font-bold text-slate-800 text-sm">Ask a Healthcare Knowledge Question</p>
              <p className="text-xs text-slate-500 max-w-md mt-1">
                The framework analyzes the query, selects an optimal retrieval strategy (Vector, Graph, or Hybrid), enforces fine-grained ABAC privacy, and generates grounded evidence citations.
              </p>
            </div>
          </div>
        ) : (
          history.map((msg) => {
            if (msg.type === 'user') {
              return (
                <div key={msg.id} className="flex justify-end">
                  <div className="bg-healthcare-600 text-white rounded-2xl rounded-tr-xs px-5 py-3 max-w-xl text-xs shadow-sm space-y-1">
                    <p className="font-semibold text-sm leading-relaxed">{msg.text}</p>
                    <div className="text-[10px] text-healthcare-200 flex justify-end gap-2 pt-1 border-t border-white/20">
                      <span>Purpose: {msg.purpose}</span>
                      <span>•</span>
                      <span>{msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                    </div>
                  </div>
                </div>
              );
            }

            if (msg.type === 'error') {
              return (
                <div key={msg.id} className="p-4 bg-rose-50 border border-rose-200 rounded-2xl text-xs text-rose-700 flex items-start gap-3">
                  <AlertTriangle className="w-5 h-5 shrink-0 text-rose-600" />
                  <div>
                    <p className="font-bold">Retrieval Error</p>
                    <p className="mt-0.5">{msg.text}</p>
                  </div>
                </div>
              );
            }

            const data = msg.data;
            const isEvidenceOpen = showEvidence[msg.id];

            return (
              <div key={msg.id} className="space-y-4">
                {/* Assistant Answer Box */}
                <div className="bg-slate-50 border border-slate-200 rounded-2xl p-5 text-xs space-y-4 shadow-xs">
                  {/* Pipeline Metadata Badges */}
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200/80">
                    <div className="flex flex-wrap items-center gap-2">
                      {/* Strategy Badge */}
                      <span className="px-2.5 py-1 rounded-full font-bold text-[10px] bg-indigo-50 text-indigo-700 border border-indigo-200 flex items-center gap-1">
                        <Cpu className="w-3 h-3" /> Strategy: {data.retrieval_strategy}
                      </span>

                      {/* Privacy Badge */}
                      <span className={`px-2.5 py-1 rounded-full font-bold text-[10px] flex items-center gap-1 border ${
                        data.pii_protected
                          ? 'bg-amber-50 text-amber-800 border-amber-200'
                          : 'bg-emerald-50 text-emerald-800 border-emerald-200'
                      }`}>
                        {data.pii_protected ? <ShieldAlert className="w-3 h-3 text-amber-600" /> : <ShieldCheck className="w-3 h-3 text-emerald-600" />}
                        {data.pii_protected ? `PII Protected (${data.total_redactions} masked)` : 'Clinical Authorization: Raw Identifiers'}
                      </span>

                      {/* Verification Status Badge */}
                      <span className={`px-2.5 py-1 rounded-full font-bold text-[10px] flex items-center gap-1 border ${
                        data.verification_status === 'FULLY_SUPPORTED'
                          ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                          : data.verification_status === 'PARTIALLY_SUPPORTED'
                          ? 'bg-blue-50 text-blue-800 border-blue-200'
                          : 'bg-rose-50 text-rose-800 border-rose-200'
                      }`}>
                        <CheckCircle2 className="w-3 h-3" />
                        Verification: {data.verification_status} ({Math.round(data.evidence_coverage_score * 100)}% Coverage)
                      </span>
                    </div>

                    <span className="text-[10px] text-slate-400 font-mono">
                      Model: {data.model_used}
                    </span>
                  </div>

                  {/* Strategy Rationale */}
                  <div className="p-2.5 bg-white rounded-xl border border-slate-200/60 text-[11px] text-slate-600 italic">
                    <span className="font-semibold text-slate-700 not-italic">Adaptive Routing Rationale: </span>
                    {data.strategy_rationale}
                  </div>

                  {/* Generated Answer Body */}
                  <div className="text-slate-800 leading-relaxed text-sm whitespace-pre-line font-sans">
                    {data.answer}
                  </div>

                  {/* Medical Disclaimer Banner */}
                  <div className="p-3 bg-amber-50/70 border border-amber-200/70 rounded-xl text-[11px] text-amber-800 leading-normal flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                    <span>{data.disclaimer}</span>
                  </div>

                  {/* Evidence Accordion Toggle */}
                  <div className="pt-2 border-t border-slate-200 flex justify-between items-center">
                    <button
                      onClick={() => toggleEvidence(msg.id)}
                      className="text-xs font-semibold text-healthcare-700 hover:text-healthcare-900 flex items-center gap-1.5 transition-colors"
                    >
                      {isEvidenceOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                      <span>{isEvidenceOpen ? 'Hide' : 'Inspect'} Retrieved Evidence & Graph Citations ({data.retrieved_chunks?.length || 0} chunks, {data.graph_paths?.length || 0} graph relations)</span>
                    </button>
                    <span className="text-[10px] font-mono text-slate-400">Policy: {data.matched_policy || 'STANDARD'}</span>
                  </div>

                  {/* Expandable Evidence Drawer */}
                  {isEvidenceOpen && (
                    <div className="pt-3 space-y-3 border-t border-slate-200">
                      {/* Graph Paths */}
                      {data.graph_paths?.length > 0 && (
                        <div className="p-3 bg-white rounded-xl border border-slate-200 space-y-1.5">
                          <h4 className="font-bold text-slate-800 text-xs flex items-center gap-1.5">
                            <Network className="w-3.5 h-3.5 text-healthcare-600" />
                            Multi-Hop Knowledge Graph Relationships:
                          </h4>
                          <div className="space-y-1 font-mono text-[11px] text-slate-600 max-h-36 overflow-y-auto pr-1">
                            {data.graph_paths.map((p, pIdx) => (
                              <div key={pIdx} className="p-1.5 bg-slate-50 rounded border border-slate-100">
                                {p}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Vector Document Excerpts */}
                      {data.retrieved_chunks?.length > 0 && (
                        <div className="p-3 bg-white rounded-xl border border-slate-200 space-y-2">
                          <h4 className="font-bold text-slate-800 text-xs flex items-center gap-1.5">
                            <FileText className="w-3.5 h-3.5 text-healthcare-600" />
                            Retrieved Document Chunks:
                          </h4>
                          <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                            {data.retrieved_chunks.map((c, cIdx) => (
                              <div key={cIdx} className="p-2.5 bg-slate-50 rounded-lg border border-slate-100 text-[11px] space-y-1">
                                <div className="flex items-center justify-between text-[10px] font-bold text-slate-500">
                                  <span>[{c.filename}: Chunk #{c.chunk_index}]</span>
                                  <span>Sim Score: {c.similarity_score}</span>
                                </div>
                                <p className="text-slate-700 italic">"{c.text}"</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Query Input Box */}
      <div className="bg-white rounded-2xl border border-slate-200 p-2 shadow-xs flex items-center gap-2">
        <input
          type="text"
          placeholder="Ask a medical retrieval question (e.g., 'What were the patient's lab results and clinical symptoms?')..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          disabled={loading}
          className="flex-1 px-4 py-2.5 text-xs text-slate-800 bg-transparent outline-none font-medium"
        />
        <button
          onClick={() => handleSend()}
          disabled={loading || !query.trim()}
          className={`px-5 py-2.5 rounded-xl font-semibold text-xs transition-all flex items-center gap-2 shadow-sm ${
            loading || !query.trim()
              ? 'bg-slate-100 text-slate-400 cursor-not-allowed'
              : 'bg-healthcare-600 hover:bg-healthcare-700 text-white shadow-healthcare-600/20'
          }`}
        >
          {loading ? (
            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
          ) : (
            <Send className="w-4 h-4" />
          )}
          <span>{loading ? 'Retrieving...' : 'Send Query'}</span>
        </button>
      </div>
    </div>
  );
}

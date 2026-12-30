import React, { useState } from 'react';
import { chatAPI } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  FileSearch,
  Search,
  FileText,
  Network,
  ShieldCheck,
  ShieldAlert,
  ArrowRight,
  Sliders,
  Layers
} from 'lucide-react';

export default function EvidenceViewerPage() {
  const { user } = useAuth();
  const [query, setQuery] = useState('What laboratory tests and results were documented?');
  const [purpose, setPurpose] = useState('RESEARCH');
  const [loading, setLoading] = useState(false);
  const [evidenceData, setEvidenceData] = useState(null);

  const handleInspect = async (e) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    try {
      const res = await chatAPI.query(query, purpose, 5, 2);
      setEvidenceData(res.data);
    } catch (err) {
      console.error('Evidence inspection failed:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900 tracking-tight">Retrieval Evidence & Citation Viewer</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Side-by-side inspection of vector-retrieved text passages and graph multi-hop relational paths before prompt synthesis.
        </p>
      </div>

      {/* Query Bar */}
      <form onSubmit={handleInspect} className="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-xs flex flex-col sm:flex-row gap-3 items-center">
        <div className="flex-1 flex items-center gap-2 bg-slate-50 px-3 py-2 rounded-xl border border-slate-200 text-xs w-full">
          <Search className="w-4 h-4 text-slate-400 shrink-0" />
          <input
            type="text"
            placeholder="Enter clinical test query..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="bg-transparent text-slate-800 outline-none w-full font-medium"
          />
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <select
            value={purpose}
            onChange={(e) => setPurpose(e.target.value)}
            className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-semibold text-slate-700 outline-none"
          >
            <option value="RESEARCH">RESEARCH (PII Masked)</option>
            <option value="TREATMENT">TREATMENT (Clinical Raw)</option>
            <option value="AUDIT">AUDIT</option>
          </select>

          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2 bg-healthcare-600 hover:bg-healthcare-700 text-white rounded-xl font-semibold text-xs transition-colors flex items-center gap-1.5 shadow-sm shrink-0"
          >
            {loading ? 'Inspecting...' : 'Inspect Evidence'}
          </button>
        </div>
      </form>

      {/* Side-by-Side Comparison Grid */}
      {evidenceData && (
        <div className="space-y-4">
          {/* Status Banner */}
          <div className="bg-white rounded-xl p-4 border border-slate-200 flex flex-wrap items-center justify-between gap-3 text-xs shadow-xs">
            <div className="flex items-center gap-3">
              <span className="font-bold text-slate-800">Strategy: {evidenceData.retrieval_strategy}</span>
              <span>•</span>
              <span className="text-slate-500 font-medium">Policy: {evidenceData.matched_policy || 'STANDARD'}</span>
              <span>•</span>
              <span className={`font-bold px-2 py-0.5 rounded-full text-[10px] border ${
                evidenceData.pii_protected
                  ? 'bg-amber-50 text-amber-800 border-amber-200'
                  : 'bg-emerald-50 text-emerald-800 border-emerald-200'
              }`}>
                {evidenceData.pii_protected ? `PII Redacted (${evidenceData.total_redactions} masked)` : 'Raw Clinical View'}
              </span>
            </div>

            <span className="font-semibold text-slate-700">
              Coverage Score: {Math.round(evidenceData.evidence_coverage_score * 100)}% ({evidenceData.verification_status})
            </span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Vector Evidence Panel */}
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-healthcare-600" />
                  Vector Similarity Chunks ({evidenceData.retrieved_chunks?.length || 0})
                </h3>
                <span className="text-[10px] font-semibold text-slate-400">TF-IDF + Cosine Search</span>
              </div>

              <div className="space-y-3 max-h-[500px] overflow-y-auto pr-1">
                {evidenceData.retrieved_chunks?.length === 0 ? (
                  <p className="text-xs text-slate-400 p-4 text-center">No chunks returned or blocked by ABAC policy.</p>
                ) : (
                  evidenceData.retrieved_chunks.map((c, idx) => (
                    <div key={idx} className="p-3 bg-slate-50 rounded-xl border border-slate-200/60 text-xs space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-700">[{c.filename}: Chunk #{c.chunk_index}]</span>
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-mono px-1.5 py-0.5 bg-white border border-slate-200 rounded text-slate-600">
                            Score: {c.similarity_score}
                          </span>
                          <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200">
                            {c.sensitivity_level}
                          </span>
                        </div>
                      </div>
                      <p className="text-slate-700 leading-relaxed text-[11px]">"{c.text}"</p>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Knowledge Graph Evidence Panel */}
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-3">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
                  <Network className="w-4 h-4 text-teal-600" />
                  Multi-Hop Graph Relationships ({evidenceData.graph_paths?.length || 0})
                </h3>
                <span className="text-[10px] font-semibold text-slate-400">NetworkX Traversal</span>
              </div>

              <div className="space-y-2 max-h-[500px] overflow-y-auto pr-1">
                {evidenceData.graph_paths?.length === 0 ? (
                  <p className="text-xs text-slate-400 p-4 text-center">No graph relations traversed for this query.</p>
                ) : (
                  evidenceData.graph_paths.map((path, idx) => (
                    <div key={idx} className="p-2.5 bg-slate-900 text-slate-200 rounded-xl font-mono text-[11px] leading-relaxed border border-slate-800">
                      {path}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

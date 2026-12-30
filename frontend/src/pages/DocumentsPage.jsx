import React, { useState, useEffect } from 'react';
import { documentsAPI } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  FileText,
  Trash2,
  Eye,
  Filter,
  Shield,
  Clock,
  Layers,
  ChevronDown,
  ChevronUp,
  AlertCircle
} from 'lucide-react';

const SENSITIVITY_COLORS = {
  PUBLIC: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  INTERNAL: 'bg-blue-50 text-blue-700 border-blue-200',
  RESTRICTED: 'bg-amber-50 text-amber-700 border-amber-200',
  CONFIDENTIAL: 'bg-rose-50 text-rose-700 border-rose-200',
};

export default function DocumentsPage() {
  const { user } = useAuth();
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [docChunks, setDocChunks] = useState([]);
  const [loadingChunks, setLoadingChunks] = useState(false);
  const [selectedSensitivity, setSelectedSensitivity] = useState('ALL');

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      const res = await documentsAPI.list();
      setDocuments(res.data);
    } catch (err) {
      console.error('Failed to load documents:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (docId, e) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this document? This will delete all its chunks, vector embeddings, and knowledge graph records.')) return;

    try {
      await documentsAPI.delete(docId);
      setDocuments(documents.filter(d => d.id !== docId));
      if (selectedDoc?.id === docId) setSelectedDoc(null);
    } catch (err) {
      alert('Delete failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleSelectDoc = async (doc) => {
    if (selectedDoc?.id === doc.id) {
      setSelectedDoc(null);
      return;
    }
    setSelectedDoc(doc);
    setLoadingChunks(true);
    try {
      const res = await documentsAPI.getById(doc.id);
      setDocChunks(res.data.chunks || []);
    } catch (err) {
      console.error('Failed to load chunks:', err);
    } finally {
      setLoadingChunks(false);
    }
  };

  const filteredDocs = documents.filter(d => {
    if (selectedSensitivity === 'ALL') return true;
    return d.sensitivity_level === selectedSensitivity;
  });

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">Healthcare Document Library</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Ingested medical records, clinical guidelines, and research summaries protected by ABAC policies.
          </p>
        </div>

        {/* Sensitivity Filter */}
        <div className="flex items-center gap-2 bg-white px-3 py-1.5 rounded-xl border border-slate-200 text-xs shadow-xs">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-slate-500 font-medium">Sensitivity:</span>
          <select
            value={selectedSensitivity}
            onChange={(e) => setSelectedSensitivity(e.target.value)}
            className="bg-transparent font-semibold text-slate-700 outline-none cursor-pointer"
          >
            <option value="ALL">All Sensitivities</option>
            <option value="PUBLIC">PUBLIC</option>
            <option value="INTERNAL">INTERNAL</option>
            <option value="RESTRICTED">RESTRICTED</option>
            <option value="CONFIDENTIAL">CONFIDENTIAL</option>
          </select>
        </div>
      </div>

      {/* Documents List */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-3">
          {loading ? (
            <div className="p-12 text-center text-xs text-slate-400 bg-white rounded-2xl border border-slate-200">
              Loading document library...
            </div>
          ) : filteredDocs.length === 0 ? (
            <div className="p-12 text-center bg-white rounded-2xl border border-slate-200 space-y-2">
              <AlertCircle className="w-8 h-8 text-slate-300 mx-auto" />
              <p className="text-sm font-semibold text-slate-700">No documents found</p>
              <p className="text-xs text-slate-500">Your current role may lack clearance or no documents have been uploaded.</p>
            </div>
          ) : (
            filteredDocs.map((doc) => {
              const isSelected = selectedDoc?.id === doc.id;
              return (
                <div
                  key={doc.id}
                  onClick={() => handleSelectDoc(doc)}
                  className={`bg-white rounded-xl p-4 border transition-all cursor-pointer ${
                    isSelected
                      ? 'border-healthcare-500 shadow-md ring-1 ring-healthcare-500'
                      : 'border-slate-200/80 hover:border-slate-300 shadow-xs'
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-start gap-3">
                      <div className="w-9 h-9 rounded-lg bg-healthcare-50 text-healthcare-600 flex items-center justify-center shrink-0 mt-0.5">
                        <FileText className="w-5 h-5" />
                      </div>
                      <div>
                        <h3 className="text-sm font-bold text-slate-900 leading-snug">{doc.original_name}</h3>
                        <div className="flex flex-wrap items-center gap-2 mt-1.5 text-xs text-slate-500">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${SENSITIVITY_COLORS[doc.sensitivity_level] || 'bg-slate-100'}`}>
                            {doc.sensitivity_level}
                          </span>
                          <span className="font-medium text-slate-600">{doc.department}</span>
                          {doc.patient_identifier && (
                            <span className="font-mono text-[10px] px-1.5 py-0.5 bg-slate-100 rounded text-slate-600">
                              MRN: {doc.patient_identifier}
                            </span>
                          )}
                          <span className="text-[11px] text-slate-400">
                            {(doc.file_size / 1024).toFixed(1)} KB
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold px-2 py-1 bg-slate-100 rounded-lg text-slate-600 flex items-center gap-1">
                        <Layers className="w-3.5 h-3.5" /> {doc.total_chunks} Chunks
                      </span>

                      {user?.role === 'ADMINISTRATOR' && (
                        <button
                          onClick={(e) => handleDelete(doc.id, e)}
                          title="Delete Document"
                          className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Chunks Inspection Drawer */}
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs flex flex-col h-[600px]">
          <h2 className="font-bold text-sm text-slate-900 border-b border-slate-100 pb-3 flex items-center justify-between">
            <span>Document Chunks & PII Audit</span>
            {selectedDoc && (
              <span className="text-[10px] font-mono text-slate-400">ID: {selectedDoc.id.slice(0, 8)}...</span>
            )}
          </h2>

          <div className="flex-1 overflow-y-auto mt-3 space-y-3 pr-1">
            {!selectedDoc ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-6 text-slate-400">
                <FileText className="w-10 h-10 text-slate-200 mb-2" />
                <p className="text-xs font-medium">Select a document from the left to inspect its individual text chunks and PII flags.</p>
              </div>
            ) : loadingChunks ? (
              <div className="p-8 text-center text-xs text-slate-400">Loading text chunks...</div>
            ) : docChunks.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-400">No chunks recorded for this document.</div>
            ) : (
              docChunks.map((chunk) => (
                <div key={chunk.id} className="p-3 bg-slate-50/80 rounded-xl border border-slate-200/60 text-xs space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-slate-700 text-[11px]">Chunk #{chunk.chunk_index}</span>
                    {chunk.contains_pii ? (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200">
                        PII Detected
                      </span>
                    ) : (
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-500">
                        De-identified
                      </span>
                    )}
                  </div>
                  <p className="text-slate-600 leading-relaxed font-sans text-[11px] line-clamp-4 hover:line-clamp-none transition-all">
                    "{chunk.text}"
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

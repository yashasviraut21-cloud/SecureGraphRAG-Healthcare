import React, { useState } from 'react';
import { documentsAPI } from '../api';
import {
  UploadCloud,
  FileCheck,
  CheckCircle,
  AlertCircle,
  Network,
  Share2,
  FileText,
  Shield,
  ArrowRight
} from 'lucide-react';

export default function UploadPage({ setActiveTab }) {
  const [file, setFile] = useState(null);
  const [department, setDepartment] = useState('General');
  const [sensitivity, setSensitivity] = useState('INTERNAL');
  const [patientMRN, setPatientMRN] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileChange = (e) => {
    const selected = e.target.files[0];
    if (selected && selected.name.toLowerCase().endsWith('.pdf')) {
      setFile(selected);
      setError(null);
    } else {
      setError('Please select a valid PDF file.');
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a PDF file first.');
      return;
    }

    setUploading(true);
    setError(null);
    setUploadResult(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('department', department);
    formData.append('sensitivity', sensitivity);
    if (patientMRN.trim()) {
      formData.append('patient_identifier', patientMRN.trim());
    }

    try {
      const res = await documentsAPI.upload(formData);
      setUploadResult(res.data);
      setFile(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload and processing failed.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-xl font-bold text-slate-900 tracking-tight">Healthcare PDF Document Ingestion</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Upload medical summaries, clinical consults, or research papers. The pipeline automatically extracts entities, generates a knowledge graph, and indexes vectors.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200/80 p-8 shadow-xs">
        <form onSubmit={handleUpload} className="space-y-6">
          {/* Drag & Drop Zone */}
          <div className="border-2 border-dashed border-slate-300 rounded-2xl p-8 text-center hover:border-healthcare-500 transition-colors bg-slate-50/50">
            <input
              type="file"
              id="pdf-upload"
              accept=".pdf"
              onChange={handleFileChange}
              className="hidden"
            />
            <label htmlFor="pdf-upload" className="cursor-pointer flex flex-col items-center">
              <div className="w-14 h-14 rounded-2xl bg-healthcare-50 text-healthcare-600 flex items-center justify-center mb-3 shadow-inner">
                {file ? <FileCheck className="w-7 h-7 text-emerald-600" /> : <UploadCloud className="w-7 h-7" />}
              </div>
              {file ? (
                <div>
                  <p className="text-sm font-bold text-slate-800">{file.name}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{(file.size / 1024).toFixed(1)} KB — Ready for processing</p>
                </div>
              ) : (
                <div>
                  <p className="text-sm font-semibold text-slate-700">Click to browse or drag and drop healthcare PDF</p>
                  <p className="text-xs text-slate-400 mt-1">Accepts standard PDF files up to 15 MB</p>
                </div>
              )}
            </label>
          </div>

          {/* Metadata Controls */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Clinical Department</label>
              <select
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 outline-none focus:border-healthcare-500"
              >
                <option value="General">General Practice</option>
                <option value="Cardiology">Cardiology</option>
                <option value="Oncology">Oncology</option>
                <option value="Endocrinology">Endocrinology</option>
                <option value="Genomics">Clinical Genomics</option>
                <option value="Administration">Administration</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Sensitivity Level (ABAC)</label>
              <select
                value={sensitivity}
                onChange={(e) => setSensitivity(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 outline-none focus:border-healthcare-500"
              >
                <option value="PUBLIC">PUBLIC (Unrestricted)</option>
                <option value="INTERNAL">INTERNAL (Organizational)</option>
                <option value="RESTRICTED">RESTRICTED (Clinical Access)</option>
                <option value="CONFIDENTIAL">CONFIDENTIAL (High Clearance)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">Patient MRN (Optional)</label>
              <input
                type="text"
                placeholder="e.g. CARD-0042"
                value={patientMRN}
                onChange={(e) => setPatientMRN(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 outline-none focus:border-healthcare-500"
              />
            </div>
          </div>

          {error && (
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center gap-2 text-xs text-rose-700">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={uploading || !file}
            className={`w-full py-3 rounded-xl font-semibold text-xs transition-all shadow-sm flex items-center justify-center gap-2 ${
              uploading || !file
                ? 'bg-slate-200 text-slate-400 cursor-not-allowed'
                : 'bg-healthcare-600 hover:bg-healthcare-700 text-white shadow-healthcare-600/20'
            }`}
          >
            {uploading ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Executing Extraction & Knowledge Graph Generation...</span>
              </>
            ) : (
              <>
                <UploadCloud className="w-4 h-4" />
                <span>Upload & Process Healthcare Document</span>
              </>
            )}
          </button>
        </form>
      </div>

      {/* Upload Success Report */}
      {uploadResult && (
        <div className="bg-white rounded-2xl border border-emerald-200 p-6 shadow-xs space-y-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-100 text-emerald-700 flex items-center justify-center">
              <CheckCircle className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-bold text-slate-900 text-sm">Document Processed Successfully!</h3>
              <p className="text-xs text-slate-500">Document ID: {uploadResult.document_id}</p>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-medium">Text Length</span>
              <p className="font-bold text-slate-900 mt-1">{uploadResult.text_length} chars</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-medium">Chunks Created</span>
              <p className="font-bold text-slate-900 mt-1">{uploadResult.total_chunks} chunks</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-medium">Graph Nodes</span>
              <p className="font-bold text-emerald-600 mt-1">{uploadResult.graph_summary?.nodes} nodes</p>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200/60">
              <span className="text-slate-400 font-medium">Relationships</span>
              <p className="font-bold text-teal-600 mt-1">{uploadResult.graph_summary?.edges} edges</p>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={() => setActiveTab('graph')}
              className="px-4 py-2 bg-healthcare-50 text-healthcare-700 hover:bg-healthcare-100 rounded-xl font-semibold text-xs flex items-center gap-1.5 transition-colors"
            >
              Explore in Knowledge Graph <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setActiveTab('chat')}
              className="px-4 py-2 bg-healthcare-600 hover:bg-healthcare-700 text-white rounded-xl font-semibold text-xs flex items-center gap-1.5 transition-colors shadow-sm"
            >
              Query Document in Chat <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

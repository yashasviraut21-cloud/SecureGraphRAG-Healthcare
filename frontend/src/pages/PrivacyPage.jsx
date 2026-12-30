import React, { useState, useEffect } from 'react';
import { policiesAPI } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  Lock,
  ShieldCheck,
  ShieldAlert,
  Edit2,
  Check,
  X,
  FileKey,
  Eye,
  EyeOff
} from 'lucide-react';

export default function PrivacyPage() {
  const { user } = useAuth();
  const [policies, setPolicies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editingPolicy, setEditingPolicy] = useState(null);

  useEffect(() => {
    loadPolicies();
  }, []);

  const loadPolicies = async () => {
    try {
      const res = await policiesAPI.list();
      setPolicies(res.data);
    } catch (err) {
      console.error('Failed to load policies:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleToggleActive = async (policy) => {
    if (user?.role !== 'ADMINISTRATOR') return;
    try {
      await policiesAPI.update(policy.id, { is_active: !policy.is_active });
      loadPolicies();
    } catch (err) {
      alert('Policy update failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleTogglePII = async (policy) => {
    if (user?.role !== 'ADMINISTRATOR') return;
    try {
      await policiesAPI.update(policy.id, { allow_pii_view: !policy.allow_pii_view });
      loadPolicies();
    } catch (err) {
      alert('Policy update failed: ' + (err.response?.data?.detail || err.message));
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900 tracking-tight">Privacy & Attribute-Based Access Control (ABAC)</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Fine-grained authorization rules enforcing role boundaries, document sensitivity tiers, and mandatory PII de-identification before LLM context construction.
        </p>
      </div>

      {/* Policies Table */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <Lock className="w-4 h-4 text-healthcare-600" />
            <h2 className="font-bold text-sm text-slate-900">Active ABAC Access Control Policies</h2>
          </div>
          {user?.role === 'ADMINISTRATOR' ? (
            <span className="text-[11px] font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
              Admin Edit Mode Enabled
            </span>
          ) : (
            <span className="text-[11px] text-slate-400">Read-Only View</span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-600">
                <th className="py-3 px-3 font-semibold">Policy Name</th>
                <th className="py-3 px-3 font-semibold">Target Role</th>
                <th className="py-3 px-3 font-semibold">Department</th>
                <th className="py-3 px-3 font-semibold">Min Clearance</th>
                <th className="py-3 px-3 font-semibold">Allowed Sensitivities</th>
                <th className="py-3 px-3 font-semibold">Allowed Purposes</th>
                <th className="py-3 px-3 font-semibold">Allow Raw PII</th>
                <th className="py-3 px-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="py-6 text-center text-slate-400">Loading access policies...</td>
                </tr>
              ) : (
                policies.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/60 transition-colors">
                    <td className="py-3 px-3">
                      <p className="font-bold text-slate-900">{p.name}</p>
                      <p className="text-[10px] text-slate-400 line-clamp-1">{p.description}</p>
                    </td>
                    <td className="py-3 px-3">
                      <span className="font-semibold text-slate-700 bg-slate-100 px-2 py-0.5 rounded">
                        {p.target_role}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-slate-600">{p.target_department}</td>
                    <td className="py-3 px-3 font-mono text-[11px] text-slate-600">{p.min_clearance}</td>
                    <td className="py-3 px-3">
                      <div className="flex flex-wrap gap-1">
                        {p.allowed_sensitivities?.map((s, idx) => (
                          <span key={idx} className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-100">
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <span className="text-[10px] text-slate-500 font-medium">
                        {p.allowed_purposes?.join(', ')}
                      </span>
                    </td>
                    <td className="py-3 px-3">
                      <button
                        onClick={() => handleTogglePII(p)}
                        disabled={user?.role !== 'ADMINISTRATOR'}
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold border transition-all ${
                          p.allow_pii_view
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-amber-50 text-amber-700 border-amber-200'
                        } ${user?.role === 'ADMINISTRATOR' ? 'cursor-pointer hover:opacity-80' : 'cursor-default'}`}
                      >
                        {p.allow_pii_view ? <Eye className="w-3 h-3" /> : <EyeOff className="w-3 h-3" />}
                        {p.allow_pii_view ? 'Visible' : 'Masked (PII Protected)'}
                      </button>
                    </td>
                    <td className="py-3 px-3">
                      <button
                        onClick={() => handleToggleActive(p)}
                        disabled={user?.role !== 'ADMINISTRATOR'}
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                          p.is_active
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-slate-100 text-slate-500 border-slate-200'
                        } ${user?.role === 'ADMINISTRATOR' ? 'cursor-pointer' : 'cursor-default'}`}
                      >
                        {p.is_active ? 'Active' : 'Disabled'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Privacy Architecture Explainer Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-3">
          <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-teal-600" />
            Automatic PII Masking Protections
          </h3>
          <p className="text-slate-500 leading-relaxed">
            When users lacking direct clinical authority (e.g., Researchers or external collaborators) execute queries, the Privacy Engine replaces sensitive clinical identifiers across both vector passages and knowledge graph nodes before prompt construction:
          </p>
          <div className="space-y-1.5 font-mono text-[11px]">
            <div className="p-2 bg-slate-50 rounded-lg border border-slate-200/60 flex justify-between">
              <span className="text-slate-600">Patient Full Name:</span>
              <span className="font-bold text-rose-600">[REDACTED_PATIENT_NAME]</span>
            </div>
            <div className="p-2 bg-slate-50 rounded-lg border border-slate-200/60 flex justify-between">
              <span className="text-slate-600">Medical Record Number (MRN):</span>
              <span className="font-bold text-rose-600">[REDACTED_MRN]</span>
            </div>
            <div className="p-2 bg-slate-50 rounded-lg border border-slate-200/60 flex justify-between">
              <span className="text-slate-600">Graph Patient Node:</span>
              <span className="font-bold text-rose-600">[ANONYMIZED_PATIENT]</span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-3">
          <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
            <FileKey className="w-4 h-4 text-healthcare-600" />
            Sensitivity Clearance Hierarchy
          </h3>
          <p className="text-slate-500 leading-relaxed">
            Access to document chunks is strictly partitioned across four sensitivity tiers:
          </p>
          <div className="space-y-1.5">
            <div className="p-2 bg-emerald-50/60 border border-emerald-100 rounded-lg flex items-center justify-between">
              <span className="font-bold text-emerald-800">PUBLIC</span>
              <span className="text-emerald-700">Clinical practice guidelines, medical literature, public notices</span>
            </div>
            <div className="p-2 bg-blue-50/60 border border-blue-100 rounded-lg flex items-center justify-between">
              <span className="font-bold text-blue-800">INTERNAL</span>
              <span className="text-blue-700">De-identified clinical summaries and research registries</span>
            </div>
            <div className="p-2 bg-amber-50/60 border border-amber-100 rounded-lg flex items-center justify-between">
              <span className="font-bold text-amber-800">RESTRICTED</span>
              <span className="text-amber-700">Treating physician records with identifiable patient data</span>
            </div>
            <div className="p-2 bg-rose-50/60 border border-rose-100 rounded-lg flex items-center justify-between">
              <span className="font-bold text-rose-800">CONFIDENTIAL</span>
              <span className="text-rose-700">Genomic profiles, confidential pathology, VIP records</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

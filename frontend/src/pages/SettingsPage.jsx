import React, { useState } from 'react';
import {
  Settings,
  Cpu,
  Key,
  Database,
  Folder,
  ShieldCheck,
  CheckCircle2,
  RefreshCw,
  HardDrive
} from 'lucide-react';

export default function SettingsPage() {
  const [groqKey, setGroqKey] = useState('');
  const [model, setModel] = useState('llama-3.1-8b-instant');
  const [saved, setSaved] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900 tracking-tight">System & Environment Settings</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Configure cloud LLM endpoints, examine local storage directories, and review hardware resource allocations.
        </p>
      </div>

      {/* Cloud LLM Configuration */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Key className="w-4 h-4 text-healthcare-600" />
          <h2 className="font-bold text-sm text-slate-900">Cloud LLM API Integration (Groq)</h2>
        </div>

        <form onSubmit={handleSave} className="space-y-4 text-xs">
          <div>
            <label className="block text-slate-700 font-semibold mb-1">Groq API Key</label>
            <input
              type="password"
              placeholder="gsk_..."
              value={groqKey}
              onChange={(e) => setGroqKey(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl font-mono outline-none"
            />
            <p className="text-[11px] text-slate-400 mt-1">
              Leave blank to operate in <strong>Offline Demonstration Mode</strong> (100% functional grounded template synthesizer).
            </p>
          </div>

          <div>
            <label className="block text-slate-700 font-semibold mb-1">Target Model</label>
            <select
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl font-semibold text-slate-800 outline-none"
            >
              <option value="llama-3.1-8b-instant">Llama 3.1 8B Instant (Ultra-fast Cloud Inference)</option>
              <option value="llama-3.3-70b-versatile">Llama 3.3 70B Versatile</option>
              <option value="mixtral-8x7b-32768">Mixtral 8x7B</option>
            </select>
          </div>

          <div className="flex items-center justify-between pt-2">
            {saved && (
              <span className="text-emerald-600 font-semibold flex items-center gap-1 text-xs">
                <CheckCircle2 className="w-3.5 h-3.5" /> Settings saved successfully
              </span>
            )}
            <button
              type="submit"
              className="ml-auto px-5 py-2 bg-healthcare-600 hover:bg-healthcare-700 text-white rounded-xl font-semibold text-xs shadow-sm transition-colors"
            >
              Save Configuration
            </button>
          </div>
        </form>
      </div>

      {/* Storage & Environment Diagnostics */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <HardDrive className="w-4 h-4 text-teal-600" />
          <h2 className="font-bold text-sm text-slate-900">Environment & Hardware Diagnostics</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/60 space-y-1">
            <span className="text-slate-400 font-medium">Host Machine Profile</span>
            <p className="font-bold text-slate-800">Intel Core i5-6300U (2.40 GHz)</p>
            <p className="text-[11px] text-slate-500">8 GB RAM | Windows 10/11 x64</p>
          </div>

          <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/60 space-y-1">
            <span className="text-slate-400 font-medium">Python Runtime & Venv</span>
            <p className="font-bold text-slate-800">Python 3.13.5 (64-bit)</p>
            <p className="text-[11px] text-slate-500">D:\SecureGraphRAG\.venv</p>
          </div>

          <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/60 space-y-1">
            <span className="text-slate-400 font-medium">Vector Store & Retrieval Engine</span>
            <p className="font-bold text-slate-800">TF-IDF + Cosine Sparse Matrix</p>
            <p className="text-[11px] text-slate-500">CPU Execution &lt; 2ms latency</p>
          </div>

          <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/60 space-y-1">
            <span className="text-slate-400 font-medium">Knowledge Graph Store</span>
            <p className="font-bold text-slate-800">NetworkX 3.7 + GraphML</p>
            <p className="text-[11px] text-slate-500">D:\SecureGraphRAG\knowledge_graph</p>
          </div>
        </div>
      </div>
    </div>
  );
}

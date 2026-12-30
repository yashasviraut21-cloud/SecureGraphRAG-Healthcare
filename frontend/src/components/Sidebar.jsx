import React from 'react';
import {
  LayoutDashboard,
  FileText,
  UploadCloud,
  Network,
  MessageSquareQuote,
  FileSearch,
  Lock,
  Users,
  ShieldAlert,
  BarChart3,
  Settings,
  ChevronRight
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Main Dashboard', icon: LayoutDashboard },
  { id: 'documents', label: 'Document Library', icon: FileText },
  { id: 'upload', label: 'PDF Document Upload', icon: UploadCloud },
  { id: 'graph', label: 'Knowledge Graph Explorer', icon: Network },
  { id: 'chat', label: 'AI Healthcare Chat', icon: MessageSquareQuote },
  { id: 'evidence', label: 'Retrieval Evidence Viewer', icon: FileSearch },
  { id: 'privacy', label: 'Privacy & Access Control', icon: Lock },
  { id: 'users', label: 'Users & Roles Management', icon: Users },
  { id: 'audit', label: 'Security Audit Logs', icon: ShieldAlert },
  { id: 'evaluation', label: 'Research Evaluation', icon: BarChart3 },
  { id: 'settings', label: 'System Settings', icon: Settings },
];

export default function Sidebar({ activeTab, setActiveTab }) {
  return (
    <aside className="w-64 bg-slate-900 text-slate-300 flex flex-col shrink-0 min-h-[calc(100vh-4rem)] border-r border-slate-800">
      <div className="p-4 border-b border-slate-800">
        <p className="text-[11px] uppercase tracking-wider font-bold text-slate-400">Research Framework</p>
        <p className="text-xs text-slate-300 font-medium mt-0.5">APGR Healthcare Pipeline</p>
      </div>

      <nav className="p-3 space-y-1 flex-1 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all group ${
                isActive
                  ? 'bg-healthcare-600 text-white shadow-sm font-semibold'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800/80'
              }`}
            >
              <div className="flex items-center gap-3">
                <Icon className={`w-4 h-4 transition-colors ${isActive ? 'text-white' : 'text-slate-400 group-hover:text-healthcare-400'}`} />
                <span>{item.label}</span>
              </div>
              {isActive && <ChevronRight className="w-3.5 h-3.5 text-white/80" />}
            </button>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div className="p-4 border-t border-slate-800/80 bg-slate-950/40 text-[11px] text-slate-400">
        <div className="flex items-center justify-between">
          <span>Engine Status</span>
          <span className="flex items-center gap-1.5 text-emerald-400 font-semibold">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
            Online
          </span>
        </div>
        <p className="text-[10px] text-slate-400 mt-1">CPU-Optimized GraphRAG v1.0</p>
      </div>
    </aside>
  );
}

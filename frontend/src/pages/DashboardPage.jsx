import React, { useState, useEffect } from 'react';
import { dashboardAPI } from '../api';
import {
  FileText,
  Network,
  Share2,
  HelpCircle,
  ShieldAlert,
  Lock,
  ArrowUpRight,
  Clock,
  CheckCircle2,
  XCircle,
  Cpu
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';

const COLORS = ['#0284c7', '#0d9488', '#8b5cf6', '#f59e0b', '#ec4899', '#64748b'];

export default function DashboardPage({ setActiveTab }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const res = await dashboardAPI.getStats();
      setStats(res.data);
    } catch (err) {
      console.error('Failed to load dashboard stats:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center min-h-[500px]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-4 border-healthcare-600 border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm text-slate-500 font-medium">Aggregating SecureGraphRAG Telemetry...</p>
        </div>
      </div>
    );
  }

  const summary = stats?.summary || {};
  const strategyData = Object.entries(stats?.strategy_distribution || {}).map(([name, value]) => ({
    name: name.replace('_', ' '),
    value,
  }));
  const entityData = (stats?.entity_distribution || []).slice(0, 6);

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      {/* Top Welcome Banner */}
      <div className="bg-gradient-to-r from-healthcare-700 via-healthcare-600 to-teal-600 rounded-2xl p-6 text-white shadow-lg shadow-healthcare-600/10 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-white/15 backdrop-blur-sm text-xs font-semibold mb-2">
            <Cpu className="w-3.5 h-3.5" /> CPU-Optimized Healthcare Engine Active
          </div>
          <h1 className="text-2xl font-bold tracking-tight">SecureGraphRAG Research Dashboard</h1>
          <p className="text-healthcare-100 text-sm mt-1 max-w-2xl">
            Real-time telemetry of privacy-preserving knowledge extraction, multi-hop medical reasoning, and fine-grained ABAC authorization.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setActiveTab('chat')}
            className="px-4 py-2 bg-white text-healthcare-800 rounded-xl font-semibold text-xs shadow-sm hover:bg-healthcare-50 transition-all flex items-center gap-1.5"
          >
            Ask Healthcare Query <ArrowUpRight className="w-4 h-4" />
          </button>
          <button
            onClick={() => setActiveTab('upload')}
            className="px-4 py-2 bg-healthcare-800/60 hover:bg-healthcare-800 border border-white/20 text-white rounded-xl font-semibold text-xs transition-all"
          >
            Upload PDF
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {[
          { label: 'Documents', val: summary.total_documents, icon: FileText, color: 'text-blue-600', bg: 'bg-blue-50' },
          { label: 'Text Chunks', val: summary.total_chunks, icon: Clock, color: 'text-indigo-600', bg: 'bg-indigo-50' },
          { label: 'Graph Entities', val: summary.total_entities, icon: Network, color: 'text-emerald-600', bg: 'bg-emerald-50' },
          { label: 'Relationships', val: summary.total_relationships, icon: Share2, color: 'text-teal-600', bg: 'bg-teal-50' },
          { label: 'Total Queries', val: summary.total_queries, icon: HelpCircle, color: 'text-amber-600', bg: 'bg-amber-50' },
          { label: 'ABAC Policies', val: summary.total_policies, icon: Lock, color: 'text-purple-600', bg: 'bg-purple-50' },
        ].map((m, idx) => {
          const Icon = m.icon;
          return (
            <div key={idx} className="bg-white rounded-xl p-4 border border-slate-200/80 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">{m.label}</span>
                <div className={`w-7 h-7 rounded-lg ${m.bg} ${m.color} flex items-center justify-center`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <p className="text-2xl font-bold text-slate-900 mt-2">{m.val ?? 0}</p>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Entity Distribution Bar Chart */}
        <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-slate-900 text-sm">Extracted Medical Entity Ontology</h2>
              <p className="text-xs text-slate-500">Distribution of structured healthcare concepts across knowledge graph</p>
            </div>
            <button onClick={() => setActiveTab('graph')} className="text-xs text-healthcare-600 font-semibold hover:underline">
              View Graph &rarr;
            </button>
          </div>
          <div className="h-64">
            {entityData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={entityData} margin={{ top: 10, right: 10, left: -20, bottom: 25 }}>
                  <XAxis dataKey="type" angle={-25} textAnchor="end" interval={0} tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1e293b', color: '#fff', borderRadius: '8px', fontSize: '12px' }}
                  />
                  <Bar dataKey="count" fill="#0284c7" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No entities indexed yet. Upload a document to populate.
              </div>
            )}
          </div>
        </div>

        {/* Adaptive Retrieval Strategy Breakdown */}
        <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-bold text-slate-900 text-sm">Adaptive Retrieval Strategy Routing</h2>
              <p className="text-xs text-slate-500">Automated classification between Vector, Graph, and Hybrid pipelines</p>
            </div>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
              Active Routing
            </span>
          </div>
          <div className="h-64 flex items-center justify-center">
            {strategyData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={strategyData}
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={80}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {strategyData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1e293b', color: '#fff', borderRadius: '8px', fontSize: '12px' }}
                  />
                  <Legend verticalAlign="bottom" height={36} iconSize={10} wrapperStyle={{ fontSize: '11px' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-xs text-slate-400">
                No queries recorded yet. Ask a query in the Chat interface to track strategy distribution.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Activity / Audit Feed */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="font-bold text-slate-900 text-sm flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-healthcare-600" />
              Recent Security & Retrieval Audit Events
            </h2>
            <p className="text-xs text-slate-500">Traceability log of all queries, access decisions, and privacy filters</p>
          </div>
          <button onClick={() => setActiveTab('audit')} className="text-xs text-healthcare-600 font-semibold hover:underline">
            View All Audit Logs &rarr;
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/70 text-slate-600">
                <th className="py-2.5 px-3 font-semibold">Timestamp</th>
                <th className="py-2.5 px-3 font-semibold">User</th>
                <th className="py-2.5 px-3 font-semibold">Action</th>
                <th className="py-2.5 px-3 font-semibold">Decision</th>
                <th className="py-2.5 px-3 font-semibold">Strategy</th>
                <th className="py-2.5 px-3 font-semibold">Redactions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(stats?.recent_activity || []).map((log, idx) => (
                <tr key={idx} className="hover:bg-slate-50/60 transition-colors">
                  <td className="py-2.5 px-3 text-slate-500 whitespace-nowrap">
                    {new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                  </td>
                  <td className="py-2.5 px-3 font-medium text-slate-800">
                    {log.username} <span className="text-[10px] text-slate-400">({log.user_role})</span>
                  </td>
                  <td className="py-2.5 px-3 font-mono text-[11px] text-slate-600">{log.action}</td>
                  <td className="py-2.5 px-3">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        log.access_decision === 'PERMIT'
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : 'bg-rose-50 text-rose-700 border border-rose-200'
                      }`}
                    >
                      {log.access_decision === 'PERMIT' ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
                      {log.access_decision}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-slate-600">{log.retrieval_strategy || 'N/A'}</td>
                  <td className="py-2.5 px-3 font-mono font-semibold text-slate-700">{log.entities_filtered || 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

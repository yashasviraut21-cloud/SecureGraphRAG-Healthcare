import React, { useState, useEffect, useRef } from 'react';
import { graphAPI } from '../api';
import { useAuth } from '../context/AuthContext';
import {
  Network,
  Search,
  ZoomIn,
  ZoomOut,
  RefreshCw,
  Share2,
  Info,
  ShieldCheck,
  ShieldAlert,
  ChevronRight,
  Sliders
} from 'lucide-react';

const ENTITY_COLORS = {
  PATIENT: { bg: '#38bdf8', text: '#0369a1', border: '#0284c7' },
  DISEASE: { bg: '#f43f5e', text: '#9f1239', border: '#e11d48' },
  SYMPTOM: { bg: '#f59e0b', text: '#92400e', border: '#d97706' },
  MEDICATION: { bg: '#a855f7', text: '#6b21a8', border: '#9333ea' },
  LAB_TEST: { bg: '#10b981', text: '#065f46', border: '#059669' },
  LAB_RESULT: { bg: '#06b6d4', text: '#155e75', border: '#0891b2' },
  CLINICAL_EVENT: { bg: '#6366f1', text: '#3730a3', border: '#4f46e5' },
  MEDICAL_RECORD: { bg: '#f97316', text: '#9a3412', border: '#ea580c' },
  TREATMENT: { bg: '#ec4899', text: '#9d174d', border: '#db2777' },
  UNKNOWN: { bg: '#94a3b8', text: '#334155', border: '#64748b' }
};

export default function GraphExplorerPage() {
  const { user } = useAuth();
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedNode, setSelectedNode] = useState(null);
  const [selectedType, setSelectedType] = useState('ALL');
  const [traversalResult, setTraversalResult] = useState(null);
  const [traversalDepth, setTraversalDepth] = useState(2);
  const [traversing, setTraversing] = useState(false);

  const canvasRef = useRef(null);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

  useEffect(() => {
    loadGraph();
  }, [user]);

  const loadGraph = async () => {
    setLoading(true);
    try {
      const res = await graphAPI.getGlobal();
      setGraphData(res.data);
      if (res.data.nodes?.length > 0) {
        setSelectedNode(res.data.nodes[0]);
      }
    } catch (err) {
      console.error('Failed to load knowledge graph:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleTraverse = async () => {
    if (!selectedNode) return;
    setTraversing(true);
    try {
      const res = await graphAPI.traverse([selectedNode.name], traversalDepth);
      setTraversalResult(res.data);
    } catch (err) {
      console.error('Traversal failed:', err);
    } finally {
      setTraversing(false);
    }
  };

  // Filter nodes by search and type
  const filteredNodes = (graphData.nodes || []).filter((n) => {
    const matchesSearch = n.name.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesType = selectedType === 'ALL' || n.type === selectedType;
    return matchesSearch && matchesType;
  });

  // Calculate simple radial layout positions for SVG visualization
  const nodePositions = React.useMemo(() => {
    const pos = {};
    const count = filteredNodes.length;
    const radius = Math.min(300, count * 14 + 100);
    const centerX = 350;
    const centerY = 280;

    filteredNodes.forEach((node, idx) => {
      const angle = (idx / Math.max(1, count)) * 2 * Math.PI;
      pos[node.id] = {
        x: centerX + radius * Math.cos(angle),
        y: centerY + radius * Math.sin(angle),
      };
    });
    return pos;
  }, [filteredNodes]);

  const connectedEdges = (graphData.edges || []).filter(
    (e) => e.source === selectedNode?.id || e.target === selectedNode?.id
  );

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Healthcare Knowledge Graph Explorer</h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-bold bg-healthcare-50 text-healthcare-700 border border-healthcare-200">
              {graphData.total_nodes || 0} Nodes / {graphData.total_edges || 0} Edges
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Interactive multi-hop visual explorer rendering unified medical relationships across all ingested records.
          </p>
        </div>

        {/* PII Privacy Status Indicator */}
        <div className="flex items-center gap-2">
          {graphData.pii_masked ? (
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-50 text-amber-800 border border-amber-200 text-xs font-semibold">
              <ShieldAlert className="w-4 h-4 text-amber-600" />
              <span>PII Masking Active ({graphData.masked_entity_count} masked)</span>
            </div>
          ) : (
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs font-semibold">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span>Clinical Authorization: Raw Identifiers Visible</span>
            </div>
          )}

          <button
            onClick={loadGraph}
            className="p-2 bg-white hover:bg-slate-50 text-slate-600 rounded-xl border border-slate-200 shadow-xs transition-colors"
            title="Refresh Knowledge Graph"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Main Graph Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Graph Canvas Container */}
        <div className="lg:col-span-3 bg-white rounded-2xl border border-slate-200/80 p-4 shadow-xs flex flex-col h-[650px] relative overflow-hidden">
          {/* Controls Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100 z-10">
            {/* Search */}
            <div className="flex items-center gap-2 bg-slate-50 px-3 py-1.5 rounded-xl border border-slate-200 text-xs w-64">
              <Search className="w-3.5 h-3.5 text-slate-400" />
              <input
                type="text"
                placeholder="Search medical concept..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="bg-transparent text-slate-800 outline-none w-full font-medium"
              />
            </div>

            {/* Type Filter */}
            <div className="flex items-center gap-1.5 text-xs">
              <span className="text-slate-400 font-medium">Filter Type:</span>
              <select
                value={selectedType}
                onChange={(e) => setSelectedType(e.target.value)}
                className="bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-slate-700 font-semibold outline-none text-xs"
              >
                <option value="ALL">All Entity Types</option>
                {Object.keys(ENTITY_COLORS).filter(k => k !== 'UNKNOWN').map(t => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>

            {/* Zoom Controls */}
            <div className="flex items-center gap-1 bg-slate-50 border border-slate-200 rounded-lg p-0.5">
              <button onClick={() => setZoom(z => Math.max(0.4, z - 0.15))} className="p-1 text-slate-500 hover:text-slate-900">
                <ZoomOut className="w-3.5 h-3.5" />
              </button>
              <span className="text-[10px] font-mono font-bold px-1 text-slate-600">{Math.round(zoom * 100)}%</span>
              <button onClick={() => setZoom(z => Math.min(2.5, z + 0.15))} className="p-1 text-slate-500 hover:text-slate-900">
                <ZoomIn className="w-3.5 h-3.5" />
              </button>
              <button onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }); }} className="text-[10px] px-1.5 text-slate-400 hover:text-slate-700">
                Reset
              </button>
            </div>
          </div>

          {/* Interactive SVG Canvas */}
          <div
            className="flex-1 w-full h-full relative cursor-grab active:cursor-grabbing overflow-hidden bg-radial from-slate-50/50 to-slate-100/30"
            onMouseDown={(e) => {
              setIsDragging(true);
              setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
            }}
            onMouseMove={(e) => {
              if (isDragging) {
                setPan({ x: e.clientX - dragStart.x, y: e.clientY - dragStart.y });
              }
            }}
            onMouseUp={() => setIsDragging(false)}
            onMouseLeave={() => setIsDragging(false)}
          >
            {loading ? (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                Generating GraphML topology...
              </div>
            ) : filteredNodes.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No matching nodes found for current search.
              </div>
            ) : (
              <svg
                width="100%"
                height="100%"
                className="select-none"
                style={{
                  transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
                  transformOrigin: 'center center',
                  transition: isDragging ? 'none' : 'transform 0.1s ease-out'
                }}
              >
                <defs>
                  <marker
                    id="arrowhead"
                    markerWidth="8"
                    markerHeight="6"
                    refX="18"
                    refY="3"
                    orient="auto"
                  >
                    <polygon points="0 0, 8 3, 0 6" fill="#94a3b8" />
                  </marker>
                </defs>

                {/* Edges */}
                {(graphData.edges || []).map((edge, idx) => {
                  const srcPos = nodePositions[edge.source];
                  const tgtPos = nodePositions[edge.target];
                  if (!srcPos || !tgtPos) return null;

                  const isEdgeActive =
                    edge.source === selectedNode?.id || edge.target === selectedNode?.id;

                  return (
                    <g key={idx}>
                      <line
                        x1={srcPos.x}
                        y1={srcPos.y}
                        x2={tgtPos.x}
                        y2={tgtPos.y}
                        stroke={isEdgeActive ? '#0284c7' : '#cbd5e1'}
                        strokeWidth={isEdgeActive ? 2.5 : 1.2}
                        markerEnd="url(#arrowhead)"
                      />
                      {/* Relation Label */}
                      <text
                        x={(srcPos.x + tgtPos.x) / 2}
                        y={(srcPos.y + tgtPos.y) / 2 - 4}
                        fill={isEdgeActive ? '#0369a1' : '#64748b'}
                        fontSize="9"
                        fontWeight={isEdgeActive ? 'bold' : 'normal'}
                        textAnchor="middle"
                        className="pointer-events-none"
                      >
                        {edge.relation}
                      </text>
                    </g>
                  );
                })}

                {/* Nodes */}
                {filteredNodes.map((node) => {
                  const pos = nodePositions[node.id];
                  if (!pos) return null;
                  const isSelected = selectedNode?.id === node.id;
                  const style = ENTITY_COLORS[node.type] || ENTITY_COLORS.UNKNOWN;

                  return (
                    <g
                      key={node.id}
                      transform={`translate(${pos.x}, ${pos.y})`}
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedNode(node);
                        setTraversalResult(null);
                      }}
                      className="cursor-pointer group"
                    >
                      <circle
                        r={isSelected ? 26 : 20}
                        fill={style.bg}
                        stroke={isSelected ? '#0f172a' : style.border}
                        strokeWidth={isSelected ? 3 : 1.5}
                        className="transition-all drop-shadow-sm group-hover:scale-110"
                      />
                      <text
                        y={isSelected ? 38 : 32}
                        textAnchor="middle"
                        fontSize={isSelected ? '11' : '10'}
                        fontWeight={isSelected ? 'bold' : '600'}
                        fill="#0f172a"
                        className="pointer-events-none drop-shadow-xs"
                      >
                        {node.name.length > 18 ? node.name.slice(0, 16) + '...' : node.name}
                      </text>
                    </g>
                  );
                })}
              </svg>
            )}
          </div>

          {/* Legend Bar */}
          <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center gap-3 text-[11px] text-slate-600">
            <span className="font-semibold text-slate-400">Legend:</span>
            {Object.entries(ENTITY_COLORS).filter(([k]) => k !== 'UNKNOWN').map(([type, style]) => (
              <div key={type} className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: style.bg }} />
                <span>{type}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Selected Node Details & Multi-Hop Traversal Drawer */}
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs flex flex-col h-[650px] overflow-y-auto space-y-4">
          <div className="border-b border-slate-100 pb-3">
            <h2 className="font-bold text-sm text-slate-900 flex items-center gap-2">
              <Info className="w-4 h-4 text-healthcare-600" />
              Node Inspection
            </h2>
            <p className="text-[11px] text-slate-400">Detailed attributes and multi-hop traversal</p>
          </div>

          {selectedNode ? (
            <div className="space-y-4 text-xs">
              <div>
                <span className="text-slate-400 text-[10px] uppercase font-semibold">Entity Concept</span>
                <p className="text-base font-bold text-slate-900 mt-0.5">{selectedNode.name}</p>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-100">
                  <span className="text-[10px] text-slate-400 font-medium">Type</span>
                  <p className="font-bold text-slate-800 mt-0.5">{selectedNode.type}</p>
                </div>
                <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-100">
                  <span className="text-[10px] text-slate-400 font-medium">PII Protected</span>
                  <p className="font-bold text-slate-800 mt-0.5">{selectedNode.is_pii ? 'Yes (PII)' : 'No'}</p>
                </div>
              </div>

              {/* Multi-Hop Traversal Controls */}
              <div className="p-3 bg-healthcare-50/70 border border-healthcare-100 rounded-xl space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-healthcare-900 text-xs flex items-center gap-1">
                    <Share2 className="w-3.5 h-3.5 text-healthcare-600" /> Multi-Hop Traversal
                  </span>
                  <div className="flex items-center gap-1 text-[11px]">
                    <span className="text-slate-500">Depth:</span>
                    <select
                      value={traversalDepth}
                      onChange={(e) => setTraversalDepth(Number(e.target.value))}
                      className="bg-white border border-healthcare-200 rounded px-1.5 py-0.5 text-xs font-semibold text-healthcare-800"
                    >
                      <option value="1">1 Hop</option>
                      <option value="2">2 Hops</option>
                      <option value="3">3 Hops</option>
                    </select>
                  </div>
                </div>

                <button
                  onClick={handleTraverse}
                  disabled={traversing}
                  className="w-full py-1.5 bg-healthcare-600 hover:bg-healthcare-700 text-white font-semibold rounded-lg text-xs transition-colors flex items-center justify-center gap-1.5 shadow-xs"
                >
                  {traversing ? 'Traversing Graph...' : `Traverse ${traversalDepth} Hops from Node`}
                </button>
              </div>

              {/* Traversal Results View */}
              {traversalResult && (
                <div className="p-3 bg-slate-900 text-slate-200 rounded-xl space-y-2">
                  <div className="flex items-center justify-between text-[11px] font-semibold text-healthcare-300">
                    <span>Paths Traversed ({traversalResult.paths_text?.length || 0})</span>
                    <span>Nodes: {traversalResult.total_nodes_visited}</span>
                  </div>
                  <div className="space-y-1.5 max-h-40 overflow-y-auto font-mono text-[10px] pr-1">
                    {traversalResult.paths_text?.map((p, idx) => (
                      <div key={idx} className="p-1.5 bg-slate-800/80 rounded border border-slate-700/60 leading-relaxed text-slate-300">
                        {p}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Connected Relationships List */}
              <div className="space-y-2">
                <span className="font-semibold text-slate-700 text-xs">Direct Relationships ({connectedEdges.length})</span>
                <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
                  {connectedEdges.length === 0 ? (
                    <p className="text-[11px] text-slate-400">No direct edges connected to this node.</p>
                  ) : (
                    connectedEdges.map((e, idx) => {
                      const isOut = e.source === selectedNode.id;
                      return (
                        <div key={idx} className="p-2 bg-slate-50 border border-slate-200/60 rounded-lg text-[11px] space-y-0.5">
                          <div className="flex items-center gap-1 text-[10px] font-bold text-healthcare-700">
                            <span>{isOut ? '→ OUTGOING' : '← INCOMING'}</span>
                            <span className="text-slate-400">•</span>
                            <span className="font-mono text-slate-600">{e.relation}</span>
                          </div>
                          <p className="font-semibold text-slate-800">
                            {isOut ? e.target : e.source}
                          </p>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center text-center text-slate-400 text-xs">
              Click any node on the graph canvas to inspect relations.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

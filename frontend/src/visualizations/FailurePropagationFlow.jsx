import React, { useMemo } from 'react';
import ReactFlow, { Background, Controls } from 'reactflow';
import 'reactflow/dist/style.css';

const STATUS_STYLES = {
  SUSPECTED_ORIGIN: { bg: '#3b1c06', color: '#fed7aa', border: '2px solid #f97316', label: 'SUSPECTED ORIGIN' },
  CONFIRMED_FAILURE: { bg: '#3f0b14', color: '#fecdd3', border: '2px solid #ef4444', label: 'CONFIRMED FAILURE' },
  DOWNSTREAM_AFFECTED: { bg: '#312006', color: '#fde68a', border: '1.5px solid #f59e0b', label: 'DOWNSTREAM IMPACTED' },
  HEALTHY: { bg: '#062c22', color: '#a7f3d0', border: '1.5px solid #10b981', label: 'HEALTHY' },
  UNKNOWN: { bg: '#1e293b', color: '#cbd5e1', border: '1.5px dashed #64748b', label: 'UNKNOWN' },
};

export default function FailurePropagationFlow({ dependencyGraph = {} }) {
  const { nodes, edges } = useMemo(() => {
    const rawNodes = dependencyGraph.nodes || [];
    const rawEdges = dependencyGraph.edges || [];

    // Group nodes by hop_distance_from_origin or role for clean left-to-right propagation layout
    const colBuckets = new Map();
    rawNodes.forEach((n) => {
      const col = n.hop_distance_from_origin !== null && n.hop_distance_from_origin !== undefined
        ? n.hop_distance_from_origin + 1
        : n.role === 'upstream'
        ? 0
        : n.role === 'origin_suspected'
        ? 1
        : 2;
      if (!colBuckets.has(col)) colBuckets.set(col, []);
      colBuckets.get(col).push(n);
    });

    const sortedCols = Array.from(colBuckets.keys()).sort((a, b) => a - b);
    const nList = [];
    sortedCols.forEach((col, colIdx) => {
      const bucket = colBuckets.get(col);
      bucket.forEach((n, rowIdx) => {
        const st = STATUS_STYLES[n.status] || STATUS_STYLES.UNKNOWN;
        nList.push({
          id: n.id,
          position: { x: 40 + colIdx * 280, y: 60 + rowIdx * 125 },
          data: {
            label: `${st.label}\n${n.label}\n[${(n.component_type || 'service').toUpperCase()}]`,
          },
          style: {
            background: st.bg,
            color: st.color,
            border: st.border,
            borderRadius: 12,
            padding: 12,
            fontSize: 11,
            fontWeight: 600,
            width: 225,
          },
        });
      });
    });

    const eList = rawEdges.map((edge, idx) => {
      const isConfirmed = edge.confidence_type === 'CONFIRMED';
      return {
        id: edge.relationship_id || `dep-${idx}`,
        source: edge.upstream_service,
        target: edge.downstream_service,
        animated: true,
        label: `${edge.relationship_type || edge.confidence_type}${edge.latency_impact_ms ? ` · ${edge.latency_impact_ms}ms` : ''}`,
        style: {
          stroke: isConfirmed ? '#f97316' : '#f59e0b',
          strokeWidth: 2,
          strokeDasharray: isConfirmed ? undefined : '6 4',
        },
        labelStyle: { fill: '#cbd5e1', fontSize: 10 },
      };
    });

    return { nodes: nList, edges: eList };
  }, [dependencyGraph]);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-3 text-xs">
        {Object.entries(STATUS_STYLES).map(([k, v]) => (
          <span
            key={k}
            className="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 font-semibold"
            style={{ background: v.bg, color: v.color, border: v.border }}
          >
            {v.label}
          </span>
        ))}
      </div>
      <div className="h-[460px] w-full rounded-xl border border-slate-700/70 bg-navy-950/95">
        <ReactFlow nodes={nodes} edges={edges} fitView>
          <Background color="#1e293b" gap={20} size={1} />
          <Controls />
        </ReactFlow>
      </div>
    </div>
  );
}

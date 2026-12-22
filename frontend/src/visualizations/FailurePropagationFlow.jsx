import React, { useMemo } from 'react';
import ReactFlow, { Background, Controls } from 'reactflow';
import 'reactflow/dist/style.css';

export default function FailurePropagationFlow({ dependencyGraph = {} }) {
  const { nodes, edges } = useMemo(() => {
    const origin = dependencyGraph.suspected_origin;
    const upstream = dependencyGraph.upstream_services || [];
    const downstream = dependencyGraph.downstream_services || [];
    const rawEdges = dependencyGraph.edges || [];

    const nList = [];
    upstream.forEach((svc, idx) => {
      nList.push({
        id: svc,
        position: { x: 60, y: 80 + idx * 120 },
        data: { label: `UPSTREAM\n${svc}` },
        style: {
          background: '#0c1838',
          color: '#e2e8f0',
          border: '1.5px solid #38bdf8',
          borderRadius: 12,
          padding: 12,
          fontSize: 12,
          width: 200,
        },
      });
    });

    if (origin) {
      nList.push({
        id: origin,
        position: { x: 380, y: 140 },
        data: { label: `SUSPECTED ORIGIN\n${origin}` },
        style: {
          background: '#3b0a18',
          color: '#fecdd3',
          border: '2px solid #fb7185',
          borderRadius: 12,
          padding: 14,
          fontSize: 12,
          fontWeight: 700,
          width: 220,
        },
      });
    }

    downstream.forEach((svc, idx) => {
      nList.push({
        id: svc,
        position: { x: 720, y: 80 + idx * 120 },
        data: { label: `DOWNSTREAM IMPACTED\n${svc}` },
        style: {
          background: '#2a1808',
          color: '#fde68a',
          border: '1.5px solid #f59e0b',
          borderRadius: 12,
          padding: 12,
          fontSize: 12,
          width: 210,
        },
      });
    });

    const eList = rawEdges.map((edge, idx) => {
      const isConfirmed = edge.confidence_type === 'CONFIRMED';
      return {
        id: edge.relationship_id || `dep-${idx}`,
        source: edge.upstream_service,
        target: edge.downstream_service,
        animated: true,
        label: `${edge.confidence_type}${edge.latency_impact_ms ? ` · ${edge.latency_impact_ms}ms` : ''}`,
        style: {
          stroke: isConfirmed ? '#22d3ee' : '#f59e0b',
          strokeWidth: 2,
          strokeDasharray: isConfirmed ? undefined : '6 4',
        },
        labelStyle: { fill: '#cbd5e1', fontSize: 10 },
      };
    });

    return { nodes: nList, edges: eList };
  }, [dependencyGraph]);

  return (
    <div className="h-[460px] w-full rounded-xl border border-cyan-400/20 bg-navy-950/90">
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background color="#1e3a8a" gap={20} size={1} />
        <Controls />
      </ReactFlow>
    </div>
  );
}

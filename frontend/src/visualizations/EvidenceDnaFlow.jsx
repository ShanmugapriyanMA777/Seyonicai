import React, { useMemo, useState } from 'react';
import ReactFlow, { Background, Controls, MiniMap } from 'reactflow';
import 'reactflow/dist/style.css';

export default function EvidenceDnaFlow({ incident, evidence = [], hypotheses = [], dependencyGraph = {} }) {
  const [selectedItem, setSelectedItem] = useState(null);

  const { nodes, edges } = useMemo(() => {
    if (!incident) return { nodes: [], edges: [] };
    const nList = [];
    const eList = [];

    // Column 1: Incident + Anomaly
    nList.push({
      id: 'incident-root',
      position: { x: 40, y: 150 },
      data: { label: `INCIDENT\n${incident.incident_id}\n${incident.severity}` },
      style: {
        background: '#13244d',
        color: '#fff',
        border: '2px solid #22d3ee',
        borderRadius: 12,
        padding: 12,
        fontSize: 12,
        width: 190,
      },
    });

    nList.push({
      id: 'anomaly-node',
      position: { x: 40, y: 310 },
      data: { label: `ANOMALY DOMAIN\n${incident.failure_domain}` },
      style: {
        background: '#1e1b4b',
        color: '#e0e7ff',
        border: '1px solid #818cf8',
        borderRadius: 12,
        padding: 10,
        fontSize: 11,
        width: 190,
      },
    });
    eList.push({
      id: 'e-inc-anom',
      source: 'incident-root',
      target: 'anomaly-node',
      animated: true,
      style: { stroke: '#22d3ee' },
    });

    // Column 2: Evidence items
    evidence.forEach((ev, idx) => {
      const id = `ev-${ev.evidence_id}`;
      const isContra = ev.relevance === 'contradictory';
      nList.push({
        id,
        position: { x: 310, y: 30 + idx * 95 },
        data: {
          label: `${ev.evidence_id} [${ev.source_type.toUpperCase()}]\n${ev.reference_id} · ${ev.relevance.toUpperCase()}`,
          raw: ev,
        },
        style: {
          background: isContra ? '#3b0a18' : '#092236',
          color: '#f8fafc',
          border: `1.5px solid ${isContra ? '#fb7185' : '#22d3ee'}`,
          borderRadius: 10,
          padding: 9,
          fontSize: 11,
          width: 240,
        },
      });
      eList.push({
        id: `e-anom-${id}`,
        source: 'anomaly-node',
        target: id,
        label: ev.relevance,
        style: { stroke: isContra ? '#fb7185' : '#38bdf8' },
        labelStyle: { fill: '#94a3b8', fontSize: 10 },
      });
    });

    // Column 3: Hypotheses
    hypotheses.slice(0, 4).forEach((hyp, idx) => {
      const hid = `hyp-${idx}`;
      const isWinner = hyp.status === 'selected';
      nList.push({
        id: hid,
        position: { x: 640, y: 60 + idx * 125 },
        data: {
          label: `#${hyp.rank} ${hyp.title.slice(0, 42)}...\nScore: ${(hyp.confidence_score * 100).toFixed(0)}% (${hyp.status.toUpperCase()})`,
          raw: hyp,
        },
        style: {
          background: isWinner ? '#06332b' : '#0f172a',
          color: '#fff',
          border: `2px solid ${isWinner ? '#34d399' : '#475569'}`,
          borderRadius: 12,
          padding: 10,
          fontSize: 11,
          width: 250,
        },
      });

      (hyp.supporting_evidence_ids || []).forEach((evId) => {
        if (evidence.some((e) => e.evidence_id === evId)) {
          eList.push({
            id: `e-${evId}-${hid}-sup`,
            source: `ev-${evId}`,
            target: hid,
            animated: isWinner,
            style: { stroke: '#34d399' },
          });
        }
      });

      (hyp.contradictory_evidence_ids || []).forEach((evId) => {
        if (evidence.some((e) => e.evidence_id === evId)) {
          eList.push({
            id: `e-${evId}-${hid}-con`,
            source: `ev-${evId}`,
            target: hid,
            style: { stroke: '#fb7185', strokeDasharray: '4 4' },
          });
        }
      });
    });

    // Column 4: Suspected Dependency Origin
    if (dependencyGraph?.suspected_origin) {
      nList.push({
        id: 'dep-origin',
        position: { x: 960, y: 170 },
        data: { label: `SERVICE ORIGIN\n${dependencyGraph.suspected_origin}` },
        style: {
          background: '#13244d',
          color: '#67e8f9',
          border: '1.5px solid #22d3ee',
          borderRadius: 12,
          padding: 10,
          fontSize: 11,
          width: 190,
        },
      });
      if (hypotheses.length > 0) {
        eList.push({
          id: 'e-hyp0-dep',
          source: 'hyp-0',
          target: 'dep-origin',
          style: { stroke: '#22d3ee' },
        });
      }
    }

    return { nodes: nList, edges: eList };
  }, [incident, evidence, hypotheses, dependencyGraph]);

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <div className="h-[540px] rounded-xl border border-cyan-400/20 bg-navy-950/90 lg:col-span-2">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          onNodeClick={(_, node) => setSelectedItem(node.data?.raw || { label: node.data?.label })}
        >
          <Background color="#1e3a8a" gap={20} size={1} />
          <Controls />
          <MiniMap nodeColor="#22d3ee" maskColor="rgba(4, 8, 20, 0.75)" />
        </ReactFlow>
      </div>

      <div className="glass-panel rounded-xl p-4">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
          Node Provenance Inspector
        </h3>
        <p className="mt-1 text-xs text-slate-400">
          Click any evidence or hypothesis node in the DNA Graph to inspect source references and status.
        </p>
        {selectedItem ? (
          <div className="mt-4 space-y-2 rounded-lg border border-cyan-400/20 bg-navy-900/90 p-3 text-xs">
            {Object.entries(selectedItem).map(([k, v]) => (
              <div key={k} className="border-b border-slate-800 pb-1.5">
                <span className="font-mono text-[11px] text-cyan-300">{k}: </span>
                <span className="break-all text-slate-200">
                  {typeof v === 'object' ? JSON.stringify(v) : String(v)}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-6 rounded-lg border border-dashed border-slate-700 p-6 text-center text-xs text-slate-400">
            No node selected. Click a node to verify its provenance.
          </div>
        )}
      </div>
    </div>
  );
}

import React, { useMemo, useState } from 'react';
import ReactFlow, { Background, Controls, MiniMap } from 'reactflow';
import 'reactflow/dist/style.css';

export default function EvidenceDnaFlow({ incident, evidence = [], hypotheses = [], dependencyGraph = {}, diagnosis = null }) {
  const [selectedItem, setSelectedItem] = useState(null);

  const { nodes, edges } = useMemo(() => {
    if (!incident) return { nodes: [], edges: [] };
    const nList = [];
    const eList = [];

    // Column 1: Incident Signal + Failure Domain
    nList.push({
      id: 'incident-root',
      position: { x: 30, y: 120 },
      data: {
        label: `SIGNAL / INCIDENT\n${incident.incident_id}\nSeverity: ${incident.severity}`,
        raw: { type: 'incident', incident_id: incident.incident_id, title: incident.title, severity: incident.severity, domain: incident.failure_domain },
      },
      style: {
        background: '#16254a',
        color: '#fff',
        border: '2px solid #f97316',
        borderRadius: 12,
        padding: 12,
        fontSize: 11,
        width: 200,
      },
    });

    // Column 2: Evidence items (Log, Metric, Trace, Schema/Change)
    const changeNodes = [];
    const symptomNodes = [];
    evidence.forEach((ev, idx) => {
      const id = `ev-${ev.evidence_id}`;
      const isContra = ev.relevance === 'contradictory';
      const stype = String(ev.source_type || '').toUpperCase();
      if (['SCHEMA', 'CONFIG', 'DEPLOYMENT'].includes(stype)) {
        changeNodes.push(id);
      } else if (['LOG', 'METRIC'].includes(stype)) {
        symptomNodes.push(id);
      }
      nList.push({
        id,
        position: { x: 290, y: 20 + idx * 92 },
        data: {
          label: `${ev.evidence_id} [${stype}]\n${ev.reference_id} · ${ev.relevance.toUpperCase()}`,
          raw: ev,
        },
        style: {
          background: isContra ? '#3b0a18' : ['SCHEMA', 'CONFIG', 'DEPLOYMENT'].includes(stype) ? '#2b1908' : '#111827',
          color: '#f8fafc',
          border: `1.5px solid ${isContra ? '#ef4444' : ['SCHEMA', 'CONFIG', 'DEPLOYMENT'].includes(stype) ? '#f97316' : '#f59e0b'}`,
          borderRadius: 10,
          padding: 9,
          fontSize: 11,
          width: 245,
        },
      });
      eList.push({
        id: `e-inc-${id}`,
        source: 'incident-root',
        target: id,
        label: 'correlates',
        style: { stroke: isContra ? '#ef4444' : '#94a3b8' },
        labelStyle: { fill: '#94a3b8', fontSize: 10 },
      });
    });

    // Precedes edges from Changes/Schema -> Logs/Metrics
    changeNodes.forEach((cid) => {
      symptomNodes.slice(0, 2).forEach((sid) => {
        eList.push({
          id: `e-prec-${cid}-${sid}`,
          source: cid,
          target: sid,
          label: 'precedes',
          animated: true,
          style: { stroke: '#fb923c', strokeDasharray: '3 3' },
          labelStyle: { fill: '#fb923c', fontSize: 10 },
        });
      });
    });

    // Column 3: Hypotheses
    hypotheses.slice(0, 4).forEach((hyp, idx) => {
      const hid = `hyp-${idx}`;
      const isWinner = hyp.status === 'selected';
      nList.push({
        id: hid,
        position: { x: 620, y: 40 + idx * 125 },
        data: {
          label: `#${hyp.rank} ${hyp.title.slice(0, 42)}...\n${hyp.evidence_status || hyp.status.toUpperCase()} (${(hyp.confidence_score * 100).toFixed(0)}%)`,
          raw: hyp,
        },
        style: {
          background: isWinner ? '#06332b' : '#182132',
          color: '#fff',
          border: `2px solid ${isWinner ? '#10b981' : '#475569'}`,
          borderRadius: 12,
          padding: 10,
          fontSize: 11,
          width: 255,
        },
      });

      (hyp.supporting_evidence_ids || []).forEach((evId) => {
        if (evidence.some((e) => e.evidence_id === evId)) {
          eList.push({
            id: `e-${evId}-${hid}-sup`,
            source: `ev-${evId}`,
            target: hid,
            label: 'supports',
            animated: isWinner,
            style: { stroke: '#10b981' },
            labelStyle: { fill: '#34d399', fontSize: 9 },
          });
        }
      });

      (hyp.contradictory_evidence_ids || []).forEach((evId) => {
        if (evidence.some((e) => e.evidence_id === evId)) {
          eList.push({
            id: `e-${evId}-${hid}-con`,
            source: `ev-${evId}`,
            target: hid,
            label: 'contradicts',
            style: { stroke: '#ef4444', strokeDasharray: '4 4' },
            labelStyle: { fill: '#f87171', fontSize: 9 },
          });
        }
      });
    });

    // Column 4: Root-Cause Claim + Dependency Origin
    nList.push({
      id: 'root-claim',
      position: { x: 940, y: 100 },
      data: {
        label: `ROOT-CAUSE CLAIM\n${diagnosis?.status || 'PENDING'}\n${(diagnosis?.probable_root_cause || '').slice(0, 60)}...`,
        raw: diagnosis || { status: 'PENDING' },
      },
      style: {
        background: diagnosis?.status === 'INCONCLUSIVE' ? '#3b2508' : '#0b2922',
        color: '#fff',
        border: `2px solid ${diagnosis?.status === 'INCONCLUSIVE' ? '#f59e0b' : '#10b981'}`,
        borderRadius: 12,
        padding: 11,
        fontSize: 11,
        width: 230,
      },
    });
    if (hypotheses.length > 0) {
      eList.push({
        id: 'e-hyp0-claim',
        source: 'hyp-0',
        target: 'root-claim',
        label: 'supports',
        animated: true,
        style: { stroke: '#f97316' },
        labelStyle: { fill: '#fb923c', fontSize: 10 },
      });
    }

    if (dependencyGraph?.suspected_origin) {
      nList.push({
        id: 'dep-origin',
        position: { x: 940, y: 260 },
        data: {
          label: `SUSPECTED ORIGIN\n${dependencyGraph.suspected_origin}`,
          raw: { suspected_origin: dependencyGraph.suspected_origin, blast_radius: dependencyGraph.downstream_services },
        },
        style: {
          background: '#16254a',
          color: '#fed7aa',
          border: '1.5px solid #f97316',
          borderRadius: 12,
          padding: 10,
          fontSize: 11,
          width: 230,
        },
      });
      eList.push({
        id: 'e-claim-dep',
        source: 'root-claim',
        target: 'dep-origin',
        label: 'depends_on',
        style: { stroke: '#f59e0b' },
        labelStyle: { fill: '#fbbf24', fontSize: 10 },
      });
    }

    return { nodes: nList, edges: eList };
  }, [incident, evidence, hypotheses, dependencyGraph, diagnosis]);

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <div className="h-[560px] rounded-xl border border-slate-700/70 bg-navy-950/95 lg:col-span-2">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          onNodeClick={(_, node) => setSelectedItem(node.data?.raw || { label: node.data?.label })}
        >
          <Background color="#1e293b" gap={20} size={1} />
          <Controls />
          <MiniMap nodeColor="#f97316" maskColor="rgba(5, 10, 24, 0.8)" />
        </ReactFlow>
      </div>

      <div className="glass-panel rounded-xl p-4">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
          Evidence DNA Inspector
        </h3>
        <p className="mt-1 text-xs text-slate-400">
          Click any node (Signal, Evidence, Change, Hypothesis, or Root-Cause Claim) to inspect hashes, references, and edges.
        </p>
        {selectedItem ? (
          <div className="mt-4 max-h-[450px] space-y-2 overflow-y-auto rounded-lg border border-slate-700 bg-charcoal-900 p-3 text-xs">
            {Object.entries(selectedItem).map(([k, v]) => (
              <div key={k} className="border-b border-slate-800 pb-1.5">
                <span className="font-mono text-[11px] text-orange-300">{k}: </span>
                <span className="break-all text-slate-200">
                  {typeof v === 'object' ? JSON.stringify(v) : String(v)}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-6 rounded-lg border border-dashed border-slate-700 p-6 text-center text-xs text-slate-400">
            Select a node in the Evidence DNA Graph to inspect provenance and cryptographic hash.
          </div>
        )}
      </div>
    </div>
  );
}

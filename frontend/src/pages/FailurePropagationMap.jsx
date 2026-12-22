import React from 'react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';
import FailurePropagationFlow from '../visualizations/FailurePropagationFlow';

export default function FailurePropagationMap() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to visualize failure propagation." />;
  }

  const depGraph = incidentDetail.latest_investigation?.dependency_graph || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title="Failure Propagation Map"
        subtitle="Upstream & downstream dependency paths differentiating CONFIRMED topology from INFERRED trace relationships"
      />

      <FailurePropagationFlow dependencyGraph={depGraph} />

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
          Dependency Edges & Evidence Basis
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-cyan-400/20 text-slate-400">
                <th className="py-2 pr-4">Upstream</th>
                <th className="py-2 pr-4">Downstream</th>
                <th className="py-2 pr-4">Relationship</th>
                <th className="py-2 pr-4">Verification</th>
                <th className="py-2 pr-4">Latency Impact</th>
                <th className="py-2">Evidence Ref</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {(depGraph.edges || []).map((e, idx) => (
                <tr key={idx}>
                  <td className="py-2 pr-4 font-semibold text-white">{e.upstream_service}</td>
                  <td className="py-2 pr-4 font-semibold text-cyan-200">{e.downstream_service}</td>
                  <td className="py-2 pr-4 text-slate-300">{e.relationship_type}</td>
                  <td className="py-2 pr-4">
                    <StatusPill status={e.confidence_type} />
                  </td>
                  <td className="py-2 pr-4 font-mono text-slate-300">
                    {e.latency_impact_ms ? `${e.latency_impact_ms} ms` : '—'}
                  </td>
                  <td className="py-2 font-mono text-slate-400">{e.evidence_id || e.relationship_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}

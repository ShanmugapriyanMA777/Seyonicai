import React from 'react';
import { GitBranch, ArrowRight } from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';
import FailurePropagationFlow from '../visualizations/FailurePropagationFlow';

export default function FailurePropagationMap() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to visualize failure propagation." />;
  }

  const depGraph = incidentDetail.latest_investigation?.dependency_graph || {};
  const nxMetrics = depGraph.nx_metrics || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title="Failure Propagation Map"
        subtitle="NetworkX topology & React Flow visualization distinguishing CONFIRMED_FAILURE, SUSPECTED_ORIGIN, DOWNSTREAM_AFFECTED, HEALTHY, and UNKNOWN"
        actions={
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-orange-500/35 bg-orange-500/10 px-3 py-1.5 text-xs font-semibold text-orange-300">
            <GitBranch className="h-3.5 w-3.5" />
            Blast Radius: {nxMetrics.blast_radius_count ?? (depGraph.downstream_services || []).length} Downstream Components
          </span>
        }
      />

      <FailurePropagationFlow dependencyGraph={depGraph} />

      {(depGraph.propagation_paths || []).length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
            NetworkX Computed Propagation Paths
          </h2>
          <div className="space-y-2">
            {depGraph.propagation_paths.map((path, idx) => (
              <div key={idx} className="flex flex-wrap items-center gap-2 rounded-lg bg-charcoal-800/80 px-3 py-2 text-xs">
                {path.map((node, nIdx) => (
                  <React.Fragment key={node}>
                    <span className="rounded bg-navy-800 px-2 py-0.5 font-mono text-white">{node}</span>
                    {nIdx < path.length - 1 && <ArrowRight className="h-3.5 w-3.5 text-orange-400" />}
                  </React.Fragment>
                ))}
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
          Dependency Edges &amp; Verification Basis
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-700 text-slate-400">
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
                  <td className="py-2 pr-4 font-semibold text-orange-300">{e.downstream_service}</td>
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

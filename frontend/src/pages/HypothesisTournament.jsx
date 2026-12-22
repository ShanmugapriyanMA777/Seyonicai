import React from 'react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function HypothesisTournament() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to compare competing hypotheses." />;
  }

  const hypotheses = incidentDetail.hypotheses || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Hypothesis Tournament"
        subtitle="Evidence-evaluated multi-hypothesis competition — LLM selection without supporting evidence is prohibited"
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {hypotheses.map((h) => (
          <GlassCard
            key={h.hypothesis_id}
            className={h.status === 'selected' ? 'border-emerald-400/50 shadow-cyanGlow' : ''}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="font-mono text-xs text-cyan-300">
                  RANK #{h.rank} · {h.failure_domain}
                </span>
                <h3 className="mt-1 text-base font-bold text-white">{h.title}</h3>
              </div>
              <StatusPill status={h.status.toUpperCase()} />
            </div>

            <p className="mt-2 text-xs text-slate-300">{h.description}</p>

            <div className="mt-4 grid grid-cols-3 gap-2 rounded-lg bg-navy-900/80 p-3 text-center text-xs">
              <div>
                <div className="text-slate-400">Confidence</div>
                <div className="mt-0.5 font-mono text-sm font-bold text-cyan-300">
                  {(h.confidence_score * 100).toFixed(1)}%
                </div>
              </div>
              <div>
                <div className="text-slate-400">Temporal Fit</div>
                <div className="mt-0.5 font-mono text-sm font-bold text-white">
                  {(h.temporal_consistency * 100).toFixed(0)}%
                </div>
              </div>
              <div>
                <div className="text-slate-400">Dependency Fit</div>
                <div className="mt-0.5 font-mono text-sm font-bold text-white">
                  {(h.dependency_consistency * 100).toFixed(0)}%
                </div>
              </div>
            </div>

            <div className="mt-4 space-y-2 text-xs">
              <div>
                <span className="font-semibold text-emerald-300">Supporting Evidence: </span>
                <span className="font-mono text-slate-200">
                  {(h.supporting_evidence_ids || []).join(', ') || 'None'}
                </span>
              </div>
              <div>
                <span className="font-semibold text-rose-300">Contradictory Evidence: </span>
                <span className="font-mono text-slate-200">
                  {(h.contradictory_evidence_ids || []).join(', ') || 'None'}
                </span>
              </div>
              <div>
                <span className="font-semibold text-amber-300">Missing Evidence: </span>
                <span className="text-slate-300">{(h.missing_evidence || []).join('; ') || 'None'}</span>
              </div>
            </div>
          </GlassCard>
        ))}
      </div>
    </div>
  );
}

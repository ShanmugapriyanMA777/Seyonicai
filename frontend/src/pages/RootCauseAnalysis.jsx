import React from 'react';
import { ArrowRight, AlertTriangle } from 'lucide-react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function RootCauseAnalysis() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail?.diagnosis) {
    return <EmptyState title="No Diagnosis Available" description="Select an investigated incident to view calibrated root cause." />;
  }

  const { diagnosis, confidence, incident } = incidentDetail;
  const factors = [
    { name: 'Evidence Quality', score: Math.round((confidence?.evidence_quality_score || 0) * 100) },
    { name: 'Source Reliability', score: Math.round((confidence?.source_reliability_score || 0) * 100) },
    { name: 'Temporal Align', score: Math.round((confidence?.temporal_consistency_score || 0) * 100) },
    { name: 'Metric Signal', score: Math.round((confidence?.metric_relationship_score || 0) * 100) },
    { name: 'Trace Span', score: Math.round((confidence?.trace_relationship_score || 0) * 100) },
    { name: 'Dependency Fit', score: Math.round((confidence?.dependency_consistency_score || 0) * 100) },
    { name: 'Historical Fit', score: Math.round((confidence?.historical_consistency_score || 0) * 100) },
  ];

  const isInconclusive = diagnosis.status === 'INCONCLUSIVE';
  const causalChain = diagnosis.causal_chain || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Root Cause Analysis & Confidence Intelligence"
        subtitle={`${incident.incident_id} · Calibrated Confidence Formula (${confidence?.formula_version})`}
        actions={<StatusPill status={diagnosis.status} />}
      />

      {isInconclusive && (
        <div className="flex items-center gap-3 rounded-xl border border-amber-500/45 bg-amber-500/15 px-4 py-3 text-xs text-amber-200">
          <AlertTriangle className="h-5 w-5 shrink-0 text-amber-400" />
          <div>
            <strong>INCONCLUSIVE – ADDITIONAL EVIDENCE REQUIRED:</strong> SEYONEX refused to fabricate a confirmed root cause because supporting evidence was missing or contradicted.
          </div>
        </div>
      )}

      {/* Causal Chain Visualizer */}
      {causalChain.length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
            Evidence-Grounded Causal Chain
          </h2>
          <div className="flex flex-wrap items-stretch gap-3">
            {causalChain.map((step, idx) => (
              <React.Fragment key={idx}>
                <div className="min-w-[185px] flex-1 rounded-xl border border-slate-700 bg-charcoal-800/85 p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] font-bold text-orange-400">STEP {step.step}</span>
                    <span className="rounded bg-orange-500/20 px-1.5 py-0.5 font-mono text-[10px] text-orange-200">
                      {step.evidence_id}
                    </span>
                  </div>
                  <div className="mt-1 font-bold text-white">{step.stage}</div>
                  <p className="mt-1 text-[11px] text-slate-300">{step.detail}</p>
                </div>
                {idx < causalChain.length - 1 && (
                  <div className="hidden items-center lg:flex">
                    <ArrowRight className="h-4 w-4 text-orange-400" />
                  </div>
                )}
              </React.Fragment>
            ))}
          </div>
        </GlassCard>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
            Probable Root Cause Statement
          </h2>
          <p className="mt-3 text-base font-semibold text-white">{diagnosis.probable_root_cause}</p>

          <h3 className="mt-5 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Evidence-Cited Causal Explanation
          </h3>
          <p className="mt-2 rounded-lg border border-slate-700 bg-charcoal-800/80 p-3.5 text-sm leading-relaxed text-slate-200">
            {diagnosis.causal_explanation}
          </p>

          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-3">
            <div>
              <h4 className="text-xs font-semibold uppercase text-slate-400">Cited Evidence IDs</h4>
              <div className="mt-2 flex flex-wrap gap-2">
                {(diagnosis.cited_evidence_ids || []).map((id) => (
                  <span key={id} className="rounded bg-orange-500/20 px-2.5 py-1 font-mono text-xs text-orange-200">
                    {id}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase text-rose-300">Contradictions</h4>
              <div className="mt-2 flex flex-wrap gap-2">
                {(diagnosis.contradictory_evidence_ids || []).length > 0 ? (
                  diagnosis.contradictory_evidence_ids.map((id) => (
                    <span key={id} className="rounded bg-rose-500/20 px-2.5 py-1 font-mono text-xs text-rose-200">
                      {id}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-400">None detected</span>
                )}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase text-amber-300">Missing Information</h4>
              <p className="mt-2 text-xs text-slate-300">
                {(diagnosis.missing_information || []).length > 0
                  ? diagnosis.missing_information.join(', ')
                  : 'All primary telemetry modalities present.'}
              </p>
            </div>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
            Calibrated Confidence Score
          </h2>
          <div className="mt-4 flex items-baseline gap-3">
            <span className="text-4xl font-extrabold text-orange-400">
              {((confidence?.overall_score || 0) * 100).toFixed(1)}%
            </span>
            <StatusPill status={confidence?.classification || 'INCONCLUSIVE'} />
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Contradiction/Gap Penalty: {((confidence?.contradiction_penalty || 0) * 100).toFixed(1)}%
          </p>

          <div className="mt-4 space-y-1.5 text-xs text-amber-300">
            {(confidence?.uncertainty_notes || []).map((note, idx) => (
              <div key={idx}>• {note}</div>
            ))}
          </div>
        </GlassCard>
      </div>

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
          Confidence Dimension Breakdown (%)
        </h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={factors}>
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" domain={[0, 100]} fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #f97316' }} />
              <Bar dataKey="score" fill="#f97316" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>
    </div>
  );
}

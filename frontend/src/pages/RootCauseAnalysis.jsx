import React from 'react';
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

  return (
    <div className="space-y-6">
      <PageHeader
        title="Root Cause Analysis & Confidence Intelligence"
        subtitle={`${incident.incident_id} · Empirically Calibrated Confidence Formula (${confidence?.formula_version})`}
        actions={<StatusPill status={diagnosis.status} />}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Probable Root Cause
          </h2>
          <p className="mt-3 text-base font-semibold text-white">{diagnosis.probable_root_cause}</p>

          <h3 className="mt-5 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Evidence-Cited Causal Explanation
          </h3>
          <p className="mt-2 rounded-lg border border-cyan-400/20 bg-navy-900/80 p-3.5 text-sm leading-relaxed text-slate-200">
            {diagnosis.causal_explanation}
          </p>

          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <h4 className="text-xs font-semibold uppercase text-slate-400">Cited Evidence IDs</h4>
              <div className="mt-2 flex flex-wrap gap-2">
                {(diagnosis.cited_evidence_ids || []).map((id) => (
                  <span key={id} className="rounded bg-cyan-400/20 px-2.5 py-1 font-mono text-xs text-cyan-200">
                    {id}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase text-slate-400">Missing Information</h4>
              <p className="mt-2 text-xs text-slate-300">
                {(diagnosis.missing_information || []).length > 0
                  ? diagnosis.missing_information.join(', ')
                  : 'All primary telemetry modalities present.'}
              </p>
            </div>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Calibrated Confidence Score
          </h2>
          <div className="mt-4 flex items-baseline gap-3">
            <span className="text-4xl font-extrabold text-cyan-300">
              {((confidence?.overall_score || 0) * 100).toFixed(1)}%
            </span>
            <StatusPill status={confidence?.classification || 'INCONCLUSIVE'} />
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Penalty applied: {((confidence?.contradiction_penalty || 0) * 100).toFixed(1)}%
          </p>

          <div className="mt-4 space-y-1.5 text-xs text-amber-300">
            {(confidence?.uncertainty_notes || []).map((note, idx) => (
              <div key={idx}>• {note}</div>
            ))}
          </div>
        </GlassCard>
      </div>

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
          Confidence Dimension Breakdown (%)
        </h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={factors}>
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" domain={[0, 100]} fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: '#070e23', border: '1px solid #22d3ee' }} />
              <Bar dataKey="score" fill="#22d3ee" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>
    </div>
  );
}

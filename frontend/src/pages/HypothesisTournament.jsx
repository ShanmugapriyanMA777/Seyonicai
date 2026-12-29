import React from 'react';
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function HypothesisTournament() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to compare competing hypotheses." />;
  }

  const hypotheses = incidentDetail.hypotheses || [];
  const chartData = hypotheses.map((h) => ({
    name: `#${h.rank} ${h.title.slice(0, 26)}...`,
    score: Math.round((h.confidence_score || 0) * 100),
    selected: h.status === 'selected',
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Hypothesis Tournament"
        subtitle="Competing root-cause hypotheses ranked strictly on supporting, contradictory, and missing evidence"
      />

      {chartData.length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
            Evidence-Weighted Confidence Comparison (%)
          </h2>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} layout="vertical" margin={{ left: 20 }}>
                <XAxis type="number" domain={[0, 100]} stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="name" width={190} stroke="#cbd5e1" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #f97316' }} />
                <Bar dataKey="score" radius={[0, 6, 6, 0]}>
                  {chartData.map((entry, idx) => (
                    <Cell key={idx} fill={entry.selected ? '#10b981' : '#64748b'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {hypotheses.map((h) => (
          <GlassCard
            key={h.hypothesis_id}
            className={h.status === 'selected' ? 'border-emerald-500/50 shadow-orangeGlow' : ''}
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="font-mono text-xs text-orange-300">
                  RANK #{h.rank} · {h.failure_domain}
                </span>
                <h3 className="mt-1 text-base font-bold text-white">{h.title}</h3>
              </div>
              <div className="flex flex-col items-end gap-1">
                <StatusPill status={h.evidence_status || 'INSUFFICIENT_EVIDENCE'} />
                <StatusPill status={h.status.toUpperCase()} />
              </div>
            </div>

            <p className="mt-2 text-xs text-slate-300">{h.description}</p>

            <div className="mt-4 grid grid-cols-3 gap-2 rounded-lg bg-charcoal-800/90 p-3 text-center text-xs">
              <div>
                <div className="text-slate-400">Confidence</div>
                <div className="mt-0.5 font-mono text-sm font-bold text-orange-300">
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
                <span className="font-semibold text-amber-300">Evidence Gaps: </span>
                <span className="text-slate-300">{(h.missing_evidence || []).join('; ') || 'None'}</span>
              </div>
            </div>
          </GlassCard>
        ))}
      </div>
    </div>
  );
}

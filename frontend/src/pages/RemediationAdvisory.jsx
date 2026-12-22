import React from 'react';
import { ShieldAlert, CheckCircle2, RotateCcw, AlertTriangle } from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader } from '../components/SharedUI';

export default function RemediationAdvisory() {
  const { incidentDetail } = useSeyonex();
  const adv = incidentDetail?.latest_investigation?.remediation_advisory;

  if (!incidentDetail || !adv || !adv.recommendation) {
    return (
      <EmptyState
        title="No Remediation Advisory Available"
        description="Run a LEVEL_02 investigation on the active incident to generate advisory recommendations."
      />
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Remediation Advisory"
        subtitle="Level 02 Advisory Plan — SEYONEX never executes operational changes against production systems"
        actions={
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300">
            <ShieldAlert className="h-4 w-4" />
            {adv.execution_mode || 'ADVISORY_ONLY_NO_EXECUTION'}
          </span>
        }
      />

      <GlassCard>
        <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
          Recommended Corrective Action
        </h2>
        <p className="mt-2 text-base font-semibold text-white">{adv.recommendation}</p>
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="rounded-lg border border-cyan-400/20 bg-navy-900/75 p-3.5 text-xs">
            <div className="font-semibold text-cyan-300">Expected Outcome</div>
            <p className="mt-1 text-slate-200">{adv.expected_outcome}</p>
          </div>
          <div className="rounded-lg border border-cyan-400/20 bg-navy-900/75 p-3.5 text-xs">
            <div className="font-semibold text-cyan-300">Business Impact</div>
            <p className="mt-1 text-slate-200">{adv.business_impact}</p>
          </div>
        </div>
      </GlassCard>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-300">
            <AlertTriangle className="h-4 w-4" />
            Technical Risks
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {(adv.technical_risks || []).map((r, i) => (
              <li key={i} className="rounded border border-amber-400/20 bg-amber-500/5 px-3 py-2">
                {r}
              </li>
            ))}
          </ul>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-cyan-300">
            <CheckCircle2 className="h-4 w-4" />
            Prerequisites
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {(adv.prerequisites || []).map((p, i) => (
              <li key={i} className="rounded border border-cyan-400/20 bg-navy-900/75 px-3 py-2">
                {p}
              </li>
            ))}
          </ul>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            Validation Procedure
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {(adv.validation_procedure || []).map((v, i) => (
              <li key={i} className="rounded border border-emerald-400/20 bg-emerald-500/5 px-3 py-2">
                {v}
              </li>
            ))}
          </ul>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-rose-300">
            <RotateCcw className="h-4 w-4" />
            Rollback Procedure
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {(adv.rollback_procedure || []).map((rb, i) => (
              <li key={i} className="rounded border border-rose-400/20 bg-rose-500/5 px-3 py-2">
                {rb}
              </li>
            ))}
          </ul>
        </GlassCard>
      </div>
    </div>
  );
}

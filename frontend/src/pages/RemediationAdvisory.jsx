import React from 'react';
import { AlertTriangle, CheckCircle2, HelpCircle, Lock, RotateCcw, ShieldAlert } from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, SeverityBadge } from '../components/SharedUI';

export default function RemediationAdvisory() {
  const { incidentDetail } = useSeyonex();
  const adv = incidentDetail?.latest_investigation?.remediation_advisory;

  if (!incidentDetail || !adv || !(adv.recommended_action || adv.recommendation)) {
    return (
      <EmptyState
        title="No Remediation Advisory Available"
        description="Run a LEVEL_02 investigation on the active incident to generate advisory recommendations."
      />
    );
  }

  const expectedImpactList = Array.isArray(adv.expected_impact)
    ? adv.expected_impact
    : [adv.expected_outcome].filter(Boolean);
  const risks = adv.potential_risks || adv.technical_risks || [];
  const preconditions = adv.preconditions || adv.prerequisites || [];
  const validationSteps = adv.validation_plan || adv.validation_procedure || [];
  const rollbackSteps = adv.rollback_plan || adv.rollback_procedure || [];
  const successCriteria = adv.success_criteria || [];
  const rollbackTriggers = adv.rollback_triggers || [];
  const affectedComponents = adv.affected_components || [];
  const missingInfo = adv.missing_information || [];
  const options = adv.remediation_options || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Remediation Advisor"
        subtitle="Level 2 Advisory Plan — SEYONEX never executes remediation actions against production systems"
        actions={
          <div className="flex items-center gap-2">
            <SeverityBadge severity={adv.risk_severity || 'MEDIUM'} />
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300">
              <Lock className="h-3.5 w-3.5" />
              execution_permitted = false
            </span>
          </div>
        }
      />

      {/* Recommended Action & Technical Explanation */}
      <GlassCard>
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
            1. Recommended Corrective Action
          </h2>
          <span className="font-mono text-[11px] text-emerald-300">
            {adv.execution_mode || 'ADVISORY_ONLY_NO_EXECUTION'}
          </span>
        </div>
        <p className="mt-2 text-base font-bold text-white">{adv.recommended_action || adv.recommendation}</p>
        {adv.technical_explanation && (
          <p className="mt-2 rounded-lg border border-slate-700 bg-charcoal-800/80 p-3 text-xs leading-relaxed text-slate-200">
            <strong className="text-orange-300">Technical Explanation: </strong>
            {adv.technical_explanation}
          </p>
        )}

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="rounded-lg border border-slate-700 bg-charcoal-800/75 p-3.5 text-xs">
            <div className="font-semibold text-orange-300">Expected Technical Impact</div>
            <ul className="mt-1.5 space-y-1 text-slate-200">
              {expectedImpactList.map((item, idx) => (
                <li key={idx}>• {item}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-lg border border-slate-700 bg-charcoal-800/75 p-3.5 text-xs">
            <div className="font-semibold text-orange-300">Business Impact &amp; Affected Components</div>
            <p className="mt-1 text-slate-200">{adv.business_impact}</p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {affectedComponents.map((comp) => (
                <span key={comp} className="rounded bg-navy-800 px-2 py-0.5 font-mono text-[11px] text-slate-200">
                  {comp}
                </span>
              ))}
            </div>
          </div>
        </div>
      </GlassCard>

      {/* Candidate Options Comparison */}
      {options.length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
            Evaluated Remediation Options
          </h2>
          <div className="space-y-2 text-xs">
            {options.map((opt) => (
              <div
                key={opt.rank}
                className={`rounded-lg border p-3 ${
                  opt.selected
                    ? 'border-emerald-500/45 bg-emerald-500/10'
                    : 'border-slate-700/70 bg-charcoal-800/75'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white">
                    Option #{opt.rank}: {opt.action}
                  </span>
                  <span className="font-mono text-[11px] text-emerald-300">
                    {opt.selected ? 'SELECTED ADVISORY' : 'ALTERNATIVE'}
                  </span>
                </div>
                {(opt.pros || opt.cons) && (
                  <div className="mt-1 text-[11px] text-slate-400">
                    {opt.pros && <span>Pros: {opt.pros} · </span>}
                    {opt.cons && <span>Cons: {opt.cons}</span>}
                  </div>
                )}
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      {/* Risks, Preconditions, Validation, Rollback */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <GlassCard>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-amber-300">
              <AlertTriangle className="h-4 w-4" />
              Potential Risks
            </div>
            <SeverityBadge severity={adv.risk_severity || 'MEDIUM'} />
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {risks.map((r, i) => (
              <li key={i} className="rounded border border-amber-500/25 bg-amber-500/10 px-3 py-2">
                {r}
              </li>
            ))}
          </ul>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-orange-300">
            <ShieldAlert className="h-4 w-4" />
            Preconditions &amp; Missing Information
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {preconditions.map((p, i) => (
              <li key={i} className="rounded border border-slate-700 bg-charcoal-800/75 px-3 py-2">
                {p}
              </li>
            ))}
          </ul>
          {missingInfo.length > 0 && (
            <div className="mt-3 rounded border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs text-amber-200">
              <div className="flex items-center gap-1.5 font-semibold">
                <HelpCircle className="h-3.5 w-3.5" />
                Missing Information
              </div>
              <p className="mt-1">{missingInfo.join('; ')}</p>
            </div>
          )}
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            Validation Plan &amp; Success Criteria
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {validationSteps.map((v, i) => (
              <li key={i} className="rounded border border-emerald-500/25 bg-emerald-500/10 px-3 py-2">
                {v}
              </li>
            ))}
          </ul>
          {successCriteria.length > 0 && (
            <div className="mt-3 border-t border-slate-800 pt-2.5 text-xs">
              <div className="font-semibold text-emerald-300">Success Criteria:</div>
              <ul className="mt-1 space-y-1 text-slate-300">
                {successCriteria.map((sc, i) => (
                  <li key={i}>✓ {sc}</li>
                ))}
              </ul>
            </div>
          )}
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-semibold text-rose-300">
            <RotateCcw className="h-4 w-4" />
            Rollback Plan &amp; Triggers
          </div>
          <ul className="mt-3 space-y-2 text-xs text-slate-200">
            {rollbackSteps.map((rb, i) => (
              <li key={i} className="rounded border border-rose-500/25 bg-rose-500/10 px-3 py-2">
                {rb}
              </li>
            ))}
          </ul>
          {rollbackTriggers.length > 0 && (
            <div className="mt-3 border-t border-slate-800 pt-2.5 text-xs">
              <div className="font-semibold text-rose-300">Rollback Triggers:</div>
              <ul className="mt-1 space-y-1 text-slate-300">
                {rollbackTriggers.map((rt, i) => (
                  <li key={i}>• {rt}</li>
                ))}
              </ul>
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}

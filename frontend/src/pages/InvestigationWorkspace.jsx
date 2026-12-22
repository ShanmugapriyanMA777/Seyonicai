import React from 'react';
import { CheckCircle2, FileSearch, ShieldAlert } from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, SeverityBadge, SimulatedBadge, StatusPill } from '../components/SharedUI';

export default function InvestigationWorkspace() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select or trigger an incident investigation from the top bar." />;
  }

  const { incident, latest_investigation: inv, evidence = [] } = incidentDetail;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Investigation Workspace"
        subtitle={`LangGraph Investigation ${inv?.investigation_id || ''} · Version v${inv?.version || 1}`}
        actions={
          <div className="flex items-center gap-2">
            <SimulatedBadge isSimulated={incident.is_simulated} />
            <SeverityBadge severity={incident.severity} />
            <StatusPill status={incident.status} />
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Retrieved Evidence Provenance ({evidence.length} Records)
          </h2>
          <div className="space-y-3">
            {evidence.map((ev) => (
              <div
                key={ev.full_evidence_id}
                className={`rounded-lg border p-3 text-xs ${
                  ev.relevance === 'contradictory'
                    ? 'border-rose-500/40 bg-rose-950/20'
                    : 'border-cyan-400/20 bg-navy-900/75'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-cyan-400/20 px-2 py-0.5 font-mono font-bold text-cyan-200">
                      {ev.evidence_id}
                    </span>
                    <span className="font-semibold uppercase text-slate-300">{ev.source_type}</span>
                    <span className="text-slate-400">ref: {ev.reference_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusPill status={ev.relevance.toUpperCase()} />
                    <span className="text-emerald-300">{ev.integrity_status}</span>
                  </div>
                </div>
                <p className="mt-2 text-slate-100">{ev.summary}</p>
                <div className="mt-1.5 text-[11px] text-slate-400">
                  Source: {ev.source_name} · Event TS: {ev.timestamp}
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Agent Reasoning Trace
          </h2>
          <div className="space-y-2.5 text-xs">
            {(inv?.reasoning_trace || []).map((step) => (
              <div key={step.step} className="rounded-lg border border-slate-800 bg-navy-900/80 p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-200">{step.agent}</span>
                  <span className="font-mono text-[11px] text-slate-400">{step.duration_ms}ms</span>
                </div>
                <p className="mt-1 text-slate-300">{step.reasoning}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 rounded-lg border border-emerald-400/25 bg-emerald-500/10 p-3 text-xs">
            <div className="flex items-center gap-1.5 font-semibold text-emerald-300">
              <CheckCircle2 className="h-4 w-4" />
              Evidence Validator Gate
            </div>
            <p className="mt-1 text-slate-200">{inv?.validation_result?.notes}</p>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}

import React, { useState } from 'react';
import { CheckCircle2, Cpu, Play, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, SeverityBadge, SimulatedBadge, StatusPill } from '../components/SharedUI';

const TEN_AGENTS = [
  'Agent 01: Signal Observer',
  'Agent 02: Incident Detector',
  'Agent 03: Hypothesis Generator',
  'Agent 04: Evidence Investigator',
  'Agent 05: Timeline Reconstructor',
  'Agent 06: Dependency Analyst',
  'Agent 07: Root Cause Intelligence',
  'Agent 08: Evidence Validator',
  'Agent 09: Remediation Advisor',
  'Agent 10: Approval Package Generator',
];

export default function InvestigationWorkspace() {
  const { incidentDetail, refreshCore, loadIncidentDetail } = useSeyonex();
  const [rerunning, setRerunning] = useState(false);

  if (!incidentDetail) {
    return (
      <EmptyState
        title="No Incident Selected"
        description="Use Incident Intake or Quick Demo to start a new autonomous investigation."
      />
    );
  }

  const { incident, latest_investigation: inv, evidence = [], diagnosis, confidence } = incidentDetail;
  const executions = inv?.agent_executions || [];
  const execByName = Object.fromEntries(executions.map((e) => [e.agent_name, e]));
  const completedCount = TEN_AGENTS.filter((name) => execByName[name]?.status === 'COMPLETED').length;
  const progressPct = Math.round((completedCount / TEN_AGENTS.length) * 100);

  const handleRerunLevel2 = async () => {
    setRerunning(true);
    try {
      await api.investigateIncident(incident.incident_id, {
        level: 'LEVEL_02',
        actor: 'sre.lead',
        role: 'SRE_APPROVER',
      });
      await refreshCore();
      await loadIncidentDetail(incident.incident_id);
    } finally {
      setRerunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Investigation Workspace"
        subtitle={`LangGraph Investigation ${inv?.investigation_id || 'Pending'} · Version v${inv?.version || 1} · Measured Latency ${inv?.latency_ms ?? 'N/A'} ms`}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <SimulatedBadge isSimulated={incident.is_simulated} />
            <SeverityBadge severity={incident.severity} />
            <StatusPill status={incident.status} />
            <button
              disabled={rerunning}
              onClick={handleRerunLevel2}
              className="inline-flex items-center gap-1.5 rounded-lg bg-orange-500 px-3 py-1.5 text-xs font-bold text-white hover:bg-orange-400 disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5" />
              {rerunning ? 'Re-running...' : 'Re-Run Full Level 2'}
            </button>
          </div>
        }
      />

      {/* 10-Agent Workflow Real Execution Progress */}
      <GlassCard>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-orange-400">
            <Cpu className="h-4 w-4" />
            Ten-Agent LangGraph Workflow ({completedCount} / 10 Stages Completed)
          </div>
          <span className="font-mono text-xs text-slate-300">
            {inv?.level || 'N/A'} · Tool Calls: {inv?.tool_calls_count ?? 0} · Actual Stage States
          </span>
        </div>
        <div className="mb-4 h-2 w-full overflow-hidden rounded-full bg-charcoal-800">
          <div className="h-full bg-orange-500 transition-all duration-300" style={{ width: `${progressPct}%` }} />
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          {TEN_AGENTS.map((agentName, idx) => {
            const run = execByName[agentName];
            const stateLabel = run ? run.status : inv?.level === 'LEVEL_01' && idx >= 8 ? 'SKIPPED_L1_ONLY' : 'PENDING';
            return (
              <div
                key={agentName}
                className={`rounded-lg border p-3 text-xs ${
                  run?.status === 'COMPLETED'
                    ? 'border-emerald-500/35 bg-emerald-500/5'
                    : 'border-slate-700/60 bg-charcoal-800/70'
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="font-mono text-[10px] text-orange-300">AGENT {String(idx + 1).padStart(2, '0')}</span>
                  <StatusPill status={stateLabel} />
                </div>
                <div className="mt-1 font-semibold text-white">{agentName.replace(/^Agent \d+: /, '')}</div>
                <div className="mt-1 line-clamp-2 text-[11px] text-slate-400">
                  {run ? run.output_summary : 'Not executed in this run'}
                </div>
                {run && (
                  <div className="mt-1.5 font-mono text-[10px] text-slate-400">
                    {run.duration_ms} ms · {run.tokens_used} tok
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </GlassCard>

      {/* Evidence Provenance & Diagnosis Snapshot */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
            Retrieved Evidence Provenance ({evidence.length} Hashed Records)
          </h2>
          <div className="space-y-3">
            {evidence.map((ev) => (
              <div
                key={ev.full_evidence_id}
                className={`rounded-lg border p-3 text-xs ${
                  ev.relevance === 'contradictory'
                    ? 'border-rose-500/45 bg-rose-950/20'
                    : 'border-slate-700/70 bg-charcoal-800/75'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-orange-500/20 px-2 py-0.5 font-mono font-bold text-orange-300">
                      {ev.evidence_id}
                    </span>
                    <span className="font-semibold uppercase text-slate-200">{ev.source_type}</span>
                    <span className="font-mono text-slate-400">ref: {ev.reference_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusPill status={ev.relevance.toUpperCase()} />
                    <span className="text-emerald-300">{ev.integrity_status}</span>
                  </div>
                </div>
                <p className="mt-2 text-slate-100">{ev.summary}</p>
                <div className="mt-2 flex flex-wrap gap-3 font-mono text-[10px] text-slate-400">
                  <span>Source: {ev.source_name}</span>
                  <span>Method: {ev.collection_method}</span>
                  <span>Trust: {ev.trust_classification}</span>
                  {ev.content_hash && <span>SHA-256: {ev.content_hash.slice(0, 16)}...</span>}
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <div className="space-y-4">
          <GlassCard>
            <h2 className="mb-2 text-sm font-semibold uppercase tracking-wider text-orange-400">
              Diagnosis &amp; Validation Gate
            </h2>
            {diagnosis ? (
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <StatusPill status={diagnosis.status} />
                  <span className="font-mono font-bold text-orange-300">
                    {((confidence?.overall_score || 0) * 100).toFixed(1)}% ({confidence?.classification})
                  </span>
                </div>
                <p className="font-semibold text-white">{diagnosis.probable_root_cause}</p>
                <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3">
                  <div className="flex items-center gap-1.5 font-semibold text-emerald-300">
                    <ShieldCheck className="h-4 w-4" />
                    Agent 08 Evidence Validator
                  </div>
                  <p className="mt-1 text-slate-200">{inv?.validation_result?.notes}</p>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400">No diagnosis generated yet.</p>
            )}
          </GlassCard>

          <GlassCard>
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
              Agent Reasoning Trace
            </h2>
            <div className="max-h-96 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {(inv?.reasoning_trace || []).map((step) => (
                <div key={step.step} className="rounded-lg border border-slate-700/60 bg-charcoal-800/80 p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-orange-300">{step.agent}</span>
                    <span className="font-mono text-[11px] text-slate-400">{step.duration_ms}ms</span>
                  </div>
                  <p className="mt-1 text-slate-300">{step.reasoning}</p>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}

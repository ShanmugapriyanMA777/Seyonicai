import React, { useEffect, useState } from 'react';
import { Bot, Cpu, Database, Lock, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, SimulatedBadge, StatusPill } from '../components/SharedUI';

export default function SystemSettings() {
  const [sysSettings, setSysSettings] = useState(null);
  const [evalRuns, setEvalRuns] = useState([]);

  useEffect(() => {
    Promise.all([api.getSettings(), api.getEvaluationRuns()]).then(([s, ev]) => {
      setSysSettings(s);
      setEvalRuns(ev.runs || []);
    });
  }, []);

  if (!sysSettings) {
    return <div className="p-8 text-sm text-orange-300">Loading SEYONEX AI System Settings...</div>;
  }

  const { application, model_configuration: mc, agent_configuration: ac, database_status: db, connectors = [] } = sysSettings;

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Settings & Connectors"
        subtitle="Model provenance, read-only connectors, database health, agent configuration, and security posture (secrets masked)"
        actions={
          <span className="rounded-lg border border-orange-500/35 bg-orange-500/10 px-3 py-1.5 font-mono text-xs font-semibold text-orange-300">
            v{application.version} · Team {application.team}
          </span>
        }
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-bold text-orange-400">
            <Cpu className="h-4 w-4" />
            Model Configuration
          </div>
          <div className="mt-3 space-y-1.5 text-xs text-slate-200">
            <div>Provider: <strong className="font-mono">{mc.llm_provider}</strong></div>
            <div>Model ID: <strong className="font-mono">{mc.model_identifier}</strong></div>
            <div>Prompt Version: <strong className="font-mono">{mc.prompt_version}</strong></div>
            <div>Vector Engine: <strong className="font-mono">{mc.vector_backend}</strong></div>
            <div>OpenAI Key Set: <strong>{mc.openai_key_configured ? 'Configured (Masked)' : 'Not Set (Deterministic Mode)'}</strong></div>
          </div>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-bold text-emerald-400">
            <Database className="h-4 w-4" />
            Database Status
          </div>
          <div className="mt-3 space-y-1.5 text-xs text-slate-200">
            <div>Status: <StatusPill status={db.status} /></div>
            <div>Dialect: <strong className="font-mono">{db.dialect}</strong></div>
            <div>pgvector: <strong>{db.pgvector_enabled ? 'ENABLED' : 'NOT_ACTIVE'}</strong></div>
            <div>Read-Only Constraints: <strong>{String(db.read_only_constraints)}</strong></div>
          </div>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-bold text-orange-400">
            <Bot className="h-4 w-4" />
            Agent Configuration
          </div>
          <div className="mt-3 space-y-1.5 text-xs text-slate-200">
            <div>Orchestrator: <strong>{ac.orchestrator}</strong></div>
            <div>Specialized Agents: <strong>{ac.total_agents}</strong></div>
            <div>Max Validation Retries: <strong>{ac.max_retries}</strong></div>
            <div>Timeout Limit: <strong>{ac.timeout_seconds}s</strong></div>
            <div>Data Retention: <strong>{ac.data_retention_days} days</strong></div>
          </div>
        </GlassCard>

        <GlassCard>
          <div className="flex items-center gap-2 text-sm font-bold text-emerald-400">
            <Lock className="h-4 w-4" />
            Read-Only Security Status
          </div>
          <div className="mt-3 space-y-1.5 text-xs text-slate-200">
            <div>Mode: <strong className="text-emerald-300">STRICT READ-ONLY</strong></div>
            <div>Autonomous Remediation: <strong className="text-emerald-300">DISABLED</strong></div>
            <div>Team: <strong>{application.team}</strong></div>
            <div>Members: <strong>{(application.team_members || []).join(', ')}</strong></div>
          </div>
        </GlassCard>
      </div>

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
          Read-Only Telemetry Connectors
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {connectors.map((c) => (
            <div key={c.name} className="rounded-xl border border-slate-700/70 bg-charcoal-800/75 p-4 text-xs">
              <div className="flex items-start justify-between gap-2">
                <span className="font-bold text-white">{c.name}</span>
                <SimulatedBadge isSimulated={c.mode === 'simulated'} />
              </div>
              <div className="mt-2 space-y-1 text-slate-300">
                <div>Type: <span className="font-mono text-orange-300">{c.source_type}</span></div>
                <div>Endpoint: <span className="font-mono text-slate-400">{c.endpoint_masked}</span></div>
                <div className="flex items-center gap-2 pt-1">
                  <StatusPill status={c.status} />
                  <span className="inline-flex items-center gap-1 text-emerald-300">
                    <ShieldCheck className="h-3 w-3" /> Read-Only
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </GlassCard>

      {evalRuns.length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
            Measured Evaluation Benchmark History
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-700 text-slate-400">
                  <th className="py-2 pr-4">Run ID</th>
                  <th className="py-2 pr-4">Dataset</th>
                  <th className="py-2 pr-4">Precision</th>
                  <th className="py-2 pr-4">Recall</th>
                  <th className="py-2 pr-4">RC Accuracy</th>
                  <th className="py-2 pr-4">Citation Acc</th>
                  <th className="py-2 pr-4">Avg Latency</th>
                  <th className="py-2">Sec Violations</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {evalRuns.map((r) => (
                  <tr key={r.run_id}>
                    <td className="py-2 pr-4 font-mono text-orange-300">{r.run_id}</td>
                    <td className="py-2 pr-4 text-white">{r.dataset_name} ({r.total_scenarios})</td>
                    <td className="py-2 pr-4 font-mono">{(r.precision * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono">{(r.recall * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono text-emerald-300">{(r.root_cause_accuracy * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono text-orange-200">{(r.citation_correctness * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono">{r.avg_latency_ms}ms</td>
                    <td className="py-2 font-mono text-emerald-300">{r.security_violations}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      )}
    </div>
  );
}

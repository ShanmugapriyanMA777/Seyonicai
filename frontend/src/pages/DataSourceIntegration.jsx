import React, { useEffect, useState } from 'react';
import { Database, Lock } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, SimulatedBadge, StatusPill } from '../components/SharedUI';

export default function DataSourceIntegration() {
  const [sources, setSources] = useState([]);
  const [tools, setTools] = useState([]);
  const [evalRuns, setEvalRuns] = useState([]);

  useEffect(() => {
    Promise.all([api.getDataSources(), api.getTools(), api.getEvaluationRuns()]).then(([ds, tl, ev]) => {
      setSources(ds.data_sources || []);
      setTools(tl.tools || []);
      setEvalRuns(ev.runs || []);
    });
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Data Source Integration & Evaluation Registry"
        subtitle="Extensible Read-Only Connectors (Prometheus, OpenSearch, OpenTelemetry, GCP) clearly distinguished from [SIMULATED] sources"
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {sources.map((s) => (
          <GlassCard key={s.id} hover>
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Database className="h-4 w-4 text-cyan-300" />
                <span className="text-sm font-bold text-white">{s.name}</span>
              </div>
              <SimulatedBadge isSimulated={s.mode === 'simulated'} />
            </div>
            <div className="mt-3 space-y-1 text-xs text-slate-300">
              <div>Type: <span className="font-mono text-cyan-200">{s.source_type}</span></div>
              <div>Endpoint: <span className="font-mono text-slate-400">{s.endpoint_masked}</span></div>
              <div>Retention: {s.retention_days} days</div>
              <div className="flex items-center gap-2 pt-1">
                <StatusPill status={s.status} />
                <span className="inline-flex items-center gap-1 text-emerald-300">
                  <Lock className="h-3 w-3" /> Read-Only
                </span>
              </div>
            </div>
          </GlassCard>
        ))}
      </div>

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
          Reusable Investigation Tool Registry ({tools.length} Read-Only Tools)
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {tools.map((t) => (
            <div key={t.name} className="rounded-lg border border-cyan-400/20 bg-navy-900/75 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-cyan-300">{t.name}</span>
                <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                  {t.access_level} · {t.timeout_seconds}s
                </span>
              </div>
              <p className="mt-1 text-slate-300">{t.purpose}</p>
            </div>
          ))}
        </div>
      </GlassCard>

      {evalRuns.length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Automated Evaluation Benchmarks
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-cyan-400/20 text-slate-400">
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
                    <td className="py-2 pr-4 font-mono text-cyan-300">{r.run_id}</td>
                    <td className="py-2 pr-4 text-white">{r.dataset_name} ({r.total_scenarios})</td>
                    <td className="py-2 pr-4 font-mono">{(r.precision * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono">{(r.recall * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono text-emerald-300">{(r.root_cause_accuracy * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4 font-mono text-cyan-200">{(r.citation_correctness * 100).toFixed(1)}%</td>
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

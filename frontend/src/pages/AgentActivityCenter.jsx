import React, { useEffect, useState } from 'react';
import { Bot } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function AgentActivityCenter() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api.getAgentsStatus().then(setData);
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Agent Activity Center"
        subtitle={data?.orchestrator || 'LangGraph Multi-Agent Orchestrator Telemetry & Execution Audit'}
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {(data?.agents || []).map((ag) => (
          <GlassCard key={ag.agent_name} hover>
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <Bot className="h-4 w-4 text-orange-400" />
                <span className="text-sm font-bold text-white">{ag.agent_name}</span>
              </div>
              <StatusPill status={ag.last_status} />
            </div>
            <p className="mt-2 text-xs text-slate-300">{ag.last_output}</p>
            <div className="mt-3 flex items-center justify-between border-t border-slate-800 pt-2 text-[11px] text-slate-400">
              <span>Runs: {ag.total_runs}</span>
              <span>Last Latency: {ag.last_duration_ms} ms</span>
              <span>Tokens: {ag.total_tokens}</span>
            </div>
          </GlassCard>
        ))}
      </div>

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-orange-400">
          Recent Agent Execution Log
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-cyan-400/20 text-slate-400">
                <th className="py-2 pr-4">Investigation</th>
                <th className="py-2 pr-4">Step</th>
                <th className="py-2 pr-4">Agent</th>
                <th className="py-2 pr-4">Output Summary</th>
                <th className="py-2 pr-4">Duration</th>
                <th className="py-2">Tokens</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {(data?.recent_executions || []).map((ex) => (
                <tr key={ex.execution_id}>
                  <td className="py-2 pr-4 font-mono text-orange-400">{ex.investigation_id}</td>
                  <td className="py-2 pr-4 font-mono text-slate-400">#{ex.step_order}</td>
                  <td className="py-2 pr-4 font-medium text-white">{ex.agent_name}</td>
                  <td className="py-2 pr-4 text-slate-300">{ex.output_summary}</td>
                  <td className="py-2 pr-4 font-mono text-slate-300">{ex.duration_ms}ms</td>
                  <td className="py-2 font-mono text-slate-400">{ex.tokens_used}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}

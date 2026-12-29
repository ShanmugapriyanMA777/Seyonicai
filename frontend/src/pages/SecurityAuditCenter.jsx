import React, { useEffect, useState } from 'react';
import { Download, Lock, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

function downloadBlob(filename, text, type) {
  const blob = new Blob([text], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function SecurityAuditCenter() {
  const [roStatus, setRoStatus] = useState(null);
  const [auditData, setAuditData] = useState({ audit_logs: [], tool_calls: [], approval_decisions: [] });
  const [incidents, setIncidents] = useState([]);
  const [agentRuns, setAgentRuns] = useState([]);
  const [activeTab, setActiveTab] = useState('audit'); // audit | tools | approvals | agents | incidents

  useEffect(() => {
    Promise.all([
      api.getReadOnlyStatus(),
      api.getSecurityAudit(),
      api.getIncidents(),
      api.getAgentsStatus(),
    ]).then(([ro, au, incRes, agRes]) => {
      setRoStatus(ro);
      setAuditData(au);
      setIncidents(incRes.incidents || []);
      setAgentRuns(agRes.recent_executions || []);
    });
  }, []);

  const exportAuditJson = () => {
    downloadBlob(
      'seyonex_audit_report.json',
      JSON.stringify({ security_posture: roStatus, ...auditData, incidents, agent_runs: agentRuns }, null, 2),
      'application/json'
    );
  };

  const exportAuditMarkdown = () => {
    const lines = [
      '# SEYONEX AI — Security & Audit Report',
      `- Read-Only Mode: ${roStatus?.read_only_mode}`,
      `- Remediation Executions: ${roStatus?.remediation_executions_count}`,
      `- Total Incidents: ${incidents.length}`,
      `- Audit Events: ${auditData.audit_logs?.length || 0}`,
      `- Read-Only Tool Calls: ${auditData.tool_calls?.length || 0}`,
      `- Approval Decisions: ${auditData.approval_decisions?.length || 0}`,
      '',
      '## Recent Audit Events',
      ...(auditData.audit_logs || []).slice(0, 40).map(
        (l) => `- [${l.timestamp}] **${l.action_type}** by \`${l.actor}\` (${l.access_mode}, policy=${l.policy_check_passed})`
      ),
    ];
    downloadBlob('seyonex_audit_report.md', lines.join('\n'), 'text/markdown');
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Audit & Security Center"
        subtitle="Incident history, agent runs, read-only tool records, approval decisions, and exportable audit logs"
        actions={
          <div className="flex flex-wrap gap-2">
            <button
              onClick={exportAuditJson}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-charcoal-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-orange-500/50"
            >
              <Download className="h-3.5 w-3.5 text-orange-400" />
              Export Audit JSON
            </button>
            <button
              onClick={exportAuditMarkdown}
              className="inline-flex items-center gap-1.5 rounded-lg bg-orange-500 px-3 py-1.5 text-xs font-bold text-white hover:bg-orange-400"
            >
              <Download className="h-3.5 w-3.5" />
              Export Audit Markdown
            </button>
          </div>
        }
      />

      {roStatus && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <GlassCard>
            <div className="flex items-center gap-2 text-sm font-bold text-emerald-300">
              <Lock className="h-4 w-4" />
              Read-Only Security Boundary
            </div>
            <div className="mt-3 space-y-1.5 text-xs text-slate-200">
              <div>Read-Only Mode: <strong>{String(roStatus.read_only_mode)}</strong></div>
              <div>Execution Permitted: <strong>{String(roStatus.allow_remediation_execution)}</strong></div>
              <div>Executed Remediations: <strong className="text-emerald-300">{roStatus.remediation_executions_count}</strong></div>
              <div>SQL Policy: <strong>{roStatus.sql_policy}</strong></div>
            </div>
          </GlassCard>

          <GlassCard>
            <div className="flex items-center gap-2 text-sm font-bold text-orange-300">
              <ShieldCheck className="h-4 w-4" />
              Active Safeguards
            </div>
            <div className="mt-3 space-y-1.5 text-xs text-slate-200">
              <div>Prompt Injection Defense: <strong>{roStatus.prompt_injection_defense}</strong></div>
              <div>Secret &amp; PII Masking: <strong>{roStatus.secret_and_pii_masking}</strong></div>
              <div>HTTP Methods: <strong>{(roStatus.allowed_http_methods || []).join(', ')}</strong></div>
              <div>DB Check: <strong className="font-mono text-[11px]">{roStatus.database_execution_constraint}</strong></div>
            </div>
          </GlassCard>

          <GlassCard>
            <div className="text-sm font-bold text-orange-300">Allowlisted Read-Only Tools ({(roStatus.tools_registered || []).length})</div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {(roStatus.allowlisted_tools || []).map((t) => (
                <span key={t} className="rounded bg-charcoal-800 px-2 py-0.5 font-mono text-[11px] text-orange-200">
                  {t}
                </span>
              ))}
            </div>
          </GlassCard>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        {[
          { key: 'audit', label: `Audit Events (${auditData.audit_logs?.length || 0})` },
          { key: 'tools', label: `Tool Calls (${auditData.tool_calls?.length || 0})` },
          { key: 'approvals', label: `Approval Decisions (${auditData.approval_decisions?.length || 0})` },
          { key: 'agents', label: `Agent Runs (${agentRuns.length})` },
          { key: 'incidents', label: `Incident History (${incidents.length})` },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setActiveTab(t.key)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              activeTab === t.key
                ? 'bg-orange-500 text-white'
                : 'border border-slate-700 bg-charcoal-800 text-slate-300'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <GlassCard>
        {activeTab === 'audit' && (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-700 text-slate-400">
                  <th className="py-2 pr-4">Audit ID</th>
                  <th className="py-2 pr-4">Actor</th>
                  <th className="py-2 pr-4">Action</th>
                  <th className="py-2 pr-4">Tool</th>
                  <th className="py-2 pr-4">Access Mode</th>
                  <th className="py-2">Policy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {(auditData.audit_logs || []).map((l) => (
                  <tr key={l.audit_id}>
                    <td className="py-2 pr-4 font-mono text-orange-300">{l.audit_id}</td>
                    <td className="py-2 pr-4 text-slate-200">{l.actor}</td>
                    <td className="py-2 pr-4 font-medium text-white">{l.action_type}</td>
                    <td className="py-2 pr-4 font-mono text-slate-300">{l.tool_name || '—'}</td>
                    <td className="py-2 pr-4"><StatusPill status={l.access_mode} /></td>
                    <td className="py-2 text-emerald-300">{l.policy_check_passed ? 'PASSED' : 'BLOCKED'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === 'tools' && (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-700 text-slate-400">
                  <th className="py-2 pr-4">Call ID</th>
                  <th className="py-2 pr-4">Incident</th>
                  <th className="py-2 pr-4">Tool</th>
                  <th className="py-2 pr-4">Access</th>
                  <th className="py-2 pr-4">Records</th>
                  <th className="py-2">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {(auditData.tool_calls || []).map((tc) => (
                  <tr key={tc.tool_call_id}>
                    <td className="py-2 pr-4 font-mono text-orange-300">{tc.tool_call_id}</td>
                    <td className="py-2 pr-4 font-mono text-slate-300">{tc.incident_id || '—'}</td>
                    <td className="py-2 pr-4 font-mono text-white">{tc.tool_name}</td>
                    <td className="py-2 pr-4"><StatusPill status={tc.access_level} /></td>
                    <td className="py-2 pr-4">{tc.record_count}</td>
                    <td className="py-2 font-mono">{tc.duration_ms}ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === 'approvals' && (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-700 text-slate-400">
                  <th className="py-2 pr-4">Decision ID</th>
                  <th className="py-2 pr-4">Incident</th>
                  <th className="py-2 pr-4">Reviewer</th>
                  <th className="py-2 pr-4">Decision</th>
                  <th className="py-2 pr-4">Executed</th>
                  <th className="py-2">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {(auditData.approval_decisions || []).map((d) => (
                  <tr key={d.decision_id}>
                    <td className="py-2 pr-4 font-mono text-orange-300">{d.decision_id}</td>
                    <td className="py-2 pr-4 font-mono text-slate-200">{d.incident_id}</td>
                    <td className="py-2 pr-4 text-white">{d.engineer_id} ({d.reviewer_role})</td>
                    <td className="py-2 pr-4"><StatusPill status={d.decision} /></td>
                    <td className="py-2 pr-4 font-mono text-emerald-300">{String(d.executed_remediation)}</td>
                    <td className="py-2 font-mono text-slate-400">{d.decided_at?.slice(0, 19)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === 'agents' && (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-700 text-slate-400">
                  <th className="py-2 pr-4">Investigation</th>
                  <th className="py-2 pr-4">Step</th>
                  <th className="py-2 pr-4">Agent</th>
                  <th className="py-2 pr-4">Output Summary</th>
                  <th className="py-2">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {agentRuns.map((a) => (
                  <tr key={a.execution_id}>
                    <td className="py-2 pr-4 font-mono text-orange-300">{a.investigation_id}</td>
                    <td className="py-2 pr-4 font-mono">#{a.step_order}</td>
                    <td className="py-2 pr-4 font-semibold text-white">{a.agent_name}</td>
                    <td className="py-2 pr-4 text-slate-300">{a.output_summary}</td>
                    <td className="py-2 font-mono">{a.duration_ms}ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === 'incidents' && (
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-700 text-slate-400">
                  <th className="py-2 pr-4">Incident ID</th>
                  <th className="py-2 pr-4">Title</th>
                  <th className="py-2 pr-4">Domain</th>
                  <th className="py-2 pr-4">Severity</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {incidents.map((inc) => (
                  <tr key={inc.incident_id}>
                    <td className="py-2 pr-4 font-mono text-orange-300">{inc.incident_id}</td>
                    <td className="py-2 pr-4 text-white">{inc.title}</td>
                    <td className="py-2 pr-4 text-slate-300">{inc.failure_domain}</td>
                    <td className="py-2 pr-4">{inc.severity}</td>
                    <td className="py-2"><StatusPill status={inc.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>
    </div>
  );
}

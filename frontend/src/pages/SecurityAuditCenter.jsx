import React, { useEffect, useState } from 'react';
import { Lock, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function SecurityAuditCenter() {
  const [roStatus, setRoStatus] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);

  useEffect(() => {
    Promise.all([api.getReadOnlyStatus(), api.getSecurityAudit()]).then(([ro, au]) => {
      setRoStatus(ro);
      setAuditLogs(au.audit_logs || []);
    });
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Security & Audit Center"
        subtitle="Strict Read-Only Enforcement, Tool Allowlisting, Prompt-Injection Quarantine & Immutable Read Audit Trail"
      />

      {roStatus && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <GlassCard>
            <div className="flex items-center gap-2 text-sm font-bold text-emerald-300">
              <Lock className="h-4 w-4" />
              Read-Only Posture
            </div>
            <div className="mt-3 space-y-1.5 text-xs text-slate-200">
              <div>Read-Only Mode: <strong>{String(roStatus.read_only_mode)}</strong></div>
              <div>Remediation Execution: <strong>{String(roStatus.allow_remediation_execution)}</strong></div>
              <div>Executed Remediations: <strong className="text-emerald-300">{roStatus.remediation_executions_count}</strong></div>
              <div>SQL Policy: <strong>{roStatus.sql_policy}</strong></div>
            </div>
          </GlassCard>

          <GlassCard>
            <div className="flex items-center gap-2 text-sm font-bold text-cyan-300">
              <ShieldCheck className="h-4 w-4" />
              Defense Layers
            </div>
            <div className="mt-3 space-y-1.5 text-xs text-slate-200">
              <div>Prompt Injection Defense: <strong>{roStatus.prompt_injection_defense}</strong></div>
              <div>Secret & PII Masking: <strong>{roStatus.secret_and_pii_masking}</strong></div>
              <div>HTTP Methods Allowed: <strong>{(roStatus.allowed_http_methods || []).join(', ')}</strong></div>
              <div>DB Guard: <strong className="font-mono text-[11px]">{roStatus.database_execution_constraint}</strong></div>
            </div>
          </GlassCard>

          <GlassCard>
            <div className="text-sm font-bold text-cyan-300">Allowlisted Read-Only Tools ({(roStatus.tools_registered || []).length})</div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {(roStatus.allowlisted_tools || []).map((t) => (
                <span key={t} className="rounded bg-navy-900 px-2 py-0.5 font-mono text-[11px] text-cyan-200">
                  {t}
                </span>
              ))}
            </div>
          </GlassCard>
        </div>
      )}

      <GlassCard>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
          Read-Only Operations Audit Trail
        </h2>
        <div className="max-h-96 overflow-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-cyan-400/20 text-slate-400">
                <th className="py-2 pr-4">Audit ID</th>
                <th className="py-2 pr-4">Actor</th>
                <th className="py-2 pr-4">Action</th>
                <th className="py-2 pr-4">Tool</th>
                <th className="py-2 pr-4">Access Mode</th>
                <th className="py-2">Policy</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {auditLogs.map((l) => (
                <tr key={l.audit_id}>
                  <td className="py-2 pr-4 font-mono text-cyan-300">{l.audit_id}</td>
                  <td className="py-2 pr-4 text-slate-200">{l.actor}</td>
                  <td className="py-2 pr-4 font-medium text-white">{l.action_type}</td>
                  <td className="py-2 pr-4 font-mono text-slate-300">{l.tool_name || '—'}</td>
                  <td className="py-2 pr-4">
                    <StatusPill status={l.access_mode} />
                  </td>
                  <td className="py-2 text-emerald-300">{l.policy_check_passed ? 'PASSED' : 'BLOCKED'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}

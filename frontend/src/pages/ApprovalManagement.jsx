import React, { useEffect, useState } from 'react';
import { Check, HelpCircle, Lock, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { useSeyonex } from '../context/SeyonexContext';
import { GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function ApprovalManagement() {
  const { refreshCore } = useSeyonex();
  const [packages, setPackages] = useState([]);
  const [engineerId, setEngineerId] = useState('sre.lead');
  const [comments, setComments] = useState('');
  const [banner, setBanner] = useState('');

  const loadApprovals = async () => {
    const res = await api.getApprovals();
    setPackages(res.packages || []);
  };

  useEffect(() => {
    loadApprovals();
  }, []);

  const submitDecision = async (packageId, decision) => {
    const res = await api.recordApprovalDecision(packageId, {
      engineer_id: engineerId || 'sre.lead',
      decision,
      comments: comments || `Human engineer recorded ${decision} via SEYONEX Console.`,
      role: 'SRE_APPROVER',
    });
    setBanner(
      `Decision '${res.decision}' recorded for ${packageId} (executed_remediation=${String(
        res.executed_remediation
      )}). ${res.advisory_notice}`
    );
    setComments('');
    await loadApprovals();
    await refreshCore();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Approval Management"
        subtitle="Human authority gate — recording APPROVE, REJECT, or REQUEST_MORE_INVESTIGATION never triggers operational execution"
        actions={
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300">
            <Lock className="h-3.5 w-3.5" />
            Human-in-the-Loop Enforced
          </span>
        }
      />

      {banner && (
        <div className="rounded-xl border border-emerald-400/40 bg-emerald-500/15 px-4 py-3 text-xs text-emerald-200">
          {banner}
        </div>
      )}

      <GlassCard>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="block text-xs font-medium text-slate-300">Approving Engineer Identifier</label>
            <input
              value={engineerId}
              onChange={(e) => setEngineerId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-cyan-400/25 bg-navy-900 px-3 py-2 text-xs text-white"
              placeholder="e.g. sre.lead"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300">Decision Rationale / Comments</label>
            <input
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              className="mt-1 w-full rounded-lg border border-cyan-400/25 bg-navy-900 px-3 py-2 text-xs text-white"
              placeholder="Optional engineering review notes..."
            />
          </div>
        </div>
      </GlassCard>

      <div className="space-y-4">
        {packages.map((pkg) => (
          <GlassCard key={pkg.package_id}>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-bold text-cyan-300">{pkg.package_id}</span>
                  <span className="font-mono text-xs text-slate-400">Incident: {pkg.incident_id}</span>
                  <span className="text-xs text-slate-400">v{pkg.version}</span>
                </div>
                <h3 className="mt-1 text-base font-semibold text-white">
                  {pkg.package_json?.incident_summary}
                </h3>
                <p className="mt-1 text-xs text-slate-300">
                  <strong>Probable Cause:</strong> {pkg.package_json?.probable_root_cause}
                </p>
                <p className="mt-1 text-xs text-cyan-200">
                  <strong>Advisory:</strong> {pkg.package_json?.remediation_recommendation}
                </p>
              </div>
              <StatusPill status={pkg.status} />
            </div>

            <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-800 pt-3">
              <button
                onClick={() => submitDecision(pkg.package_id, 'APPROVE')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500/20 px-3 py-1.5 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-400/40 hover:bg-emerald-500/30"
              >
                <Check className="h-3.5 w-3.5" />
                APPROVE (Record Only)
              </button>
              <button
                onClick={() => submitDecision(pkg.package_id, 'REJECT')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-rose-500/20 px-3 py-1.5 text-xs font-semibold text-rose-300 ring-1 ring-rose-400/40 hover:bg-rose-500/30"
              >
                <XCircle className="h-3.5 w-3.5" />
                REJECT
              </button>
              <button
                onClick={() => submitDecision(pkg.package_id, 'REQUEST_MORE_INVESTIGATION')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-300 ring-1 ring-amber-400/40 hover:bg-amber-500/30"
              >
                <HelpCircle className="h-3.5 w-3.5" />
                REQUEST MORE INVESTIGATION
              </button>
            </div>

            {(pkg.decisions || []).length > 0 && (
              <div className="mt-3 space-y-1.5 rounded-lg bg-navy-900/80 p-3 text-xs">
                <div className="font-semibold text-slate-400">Recorded Decisions Audit:</div>
                {pkg.decisions.map((d) => (
                  <div key={d.decision_id} className="flex flex-wrap items-center justify-between gap-2 text-slate-200">
                    <span>
                      <strong>{d.engineer_id}</strong> → <span className="text-cyan-300">{d.decision}</span> ({d.comments})
                    </span>
                    <span className="font-mono text-[11px] text-emerald-300">
                      executed_remediation={String(d.executed_remediation)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </GlassCard>
        ))}
      </div>
    </div>
  );
}

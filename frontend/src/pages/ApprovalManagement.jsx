import React, { useEffect, useState } from 'react';
import { Check, Download, HelpCircle, Lock, ShieldAlert, XCircle } from 'lucide-react';
import { api } from '../services/api';
import { useSeyonex } from '../context/SeyonexContext';
import { GlassCard, PageHeader, SeverityBadge, StatusPill } from '../components/SharedUI';

export default function ApprovalManagement() {
  const { refreshCore } = useSeyonex();
  const [packages, setPackages] = useState([]);
  const [engineerId, setEngineerId] = useState('sre.lead');
  const [reviewerRole, setReviewerRole] = useState('SRE_APPROVER');
  const [comments, setComments] = useState('');
  const [banner, setBanner] = useState('');
  const [errorBanner, setErrorBanner] = useState('');
  const [expandedPkg, setExpandedPkg] = useState(null);

  const loadApprovals = async () => {
    const res = await api.getApprovals();
    const list = res.packages || [];
    setPackages(list);
    if (list.length > 0 && !expandedPkg) {
      setExpandedPkg(list[0].package_id);
    }
  };

  useEffect(() => {
    loadApprovals();
  }, []);

  const submitDecision = async (packageId, decision) => {
    setBanner('');
    setErrorBanner('');
    try {
      const res = await api.recordApprovalDecision(packageId, {
        engineer_id: engineerId || 'sre.lead',
        decision,
        comments: comments || `Human engineer recorded ${decision} via SEYONEX Approval Center.`,
        role: reviewerRole,
      });
      setBanner(
        `Decision '${res.decision}' recorded for ${packageId} (execution_permitted=${String(
          res.execution_permitted
        )}, executed_remediation=${String(res.executed_remediation)}). ${res.advisory_notice}`
      );
      setComments('');
      await loadApprovals();
      await refreshCore();
    } catch (err) {
      setErrorBanner(err.response?.data?.detail || 'Authorization denied for reviewer action.');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Human Approval Center"
        subtitle="Mandatory human authority gate — decisions are recorded in the audit log only and NEVER execute remediation"
        actions={
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300">
            <Lock className="h-3.5 w-3.5" />
            execution_permitted = false
          </span>
        }
      />

      {banner && (
        <div className="rounded-xl border border-emerald-500/45 bg-emerald-500/15 px-4 py-3 text-xs text-emerald-200">
          {banner}
        </div>
      )}
      {errorBanner && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/45 bg-rose-500/15 px-4 py-3 text-xs text-rose-200">
          <ShieldAlert className="h-4 w-4 shrink-0" />
          <span>{errorBanner}</span>
        </div>
      )}

      <GlassCard>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="block text-xs font-medium text-slate-300">Reviewer Identity *</label>
            <input
              value={engineerId}
              onChange={(e) => setEngineerId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
              placeholder="e.g. sre.lead or kiruthika.s"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300">RBAC Role</label>
            <select
              value={reviewerRole}
              onChange={(e) => setReviewerRole(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
            >
              <option value="SRE_APPROVER">SRE_APPROVER (Can Record Decision)</option>
              <option value="INVESTIGATOR_VIEWER">INVESTIGATOR_VIEWER (Read-Only / Blocked)</option>
              <option value="SECURITY_AUDITOR">SECURITY_AUDITOR (Audit Only / Blocked)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300">Reviewer Comments / Rationale</label>
            <input
              value={comments}
              onChange={(e) => setComments(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
              placeholder="Engineering review notes..."
            />
          </div>
        </div>
      </GlassCard>

      <div className="space-y-4">
        {packages.map((pkg) => {
          const pj = pkg.package_json || {};
          const isOpen = expandedPkg === pkg.package_id;
          return (
            <GlassCard key={pkg.package_id}>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold text-orange-300">{pkg.package_id}</span>
                    <span className="font-mono text-xs text-slate-400">Incident: {pkg.incident_id}</span>
                    <span className="text-xs text-slate-400">v{pkg.version}</span>
                    <SeverityBadge severity={pj.severity} />
                  </div>
                  <h3 className="mt-1 text-base font-semibold text-white">{pj.incident_summary}</h3>
                  <p className="mt-1 text-xs text-slate-300">
                    <strong>Root Cause:</strong> {pj.root_cause?.description || pj.probable_root_cause}
                  </p>
                  <p className="mt-1 text-xs text-orange-200">
                    <strong>Recommended Action:</strong> {pj.recommended_action?.description || pj.remediation_recommendation}
                  </p>
                </div>

                <div className="flex flex-col items-end gap-2">
                  <StatusPill status={pkg.status} />
                  <div className="flex flex-wrap gap-1.5">
                    <a
                      href={api.getExportUrl(pkg.incident_id, 'json')}
                      className="inline-flex items-center gap-1 rounded border border-slate-600 bg-charcoal-800 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:border-orange-500/50"
                    >
                      <Download className="h-3 w-3 text-orange-400" />
                      JSON
                    </a>
                    <a
                      href={api.getExportUrl(pkg.incident_id, 'md')}
                      className="inline-flex items-center gap-1 rounded border border-slate-600 bg-charcoal-800 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:border-orange-500/50"
                    >
                      <Download className="h-3 w-3 text-orange-400" />
                      MD
                    </a>
                    <a
                      href={api.getExportUrl(pkg.incident_id, 'pdf')}
                      className="inline-flex items-center gap-1 rounded bg-orange-500 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-orange-400"
                    >
                      <Download className="h-3 w-3" />
                      PDF
                    </a>
                  </div>
                </div>
              </div>

              <button
                onClick={() => setExpandedPkg(isOpen ? null : pkg.package_id)}
                className="mt-3 text-xs font-semibold text-orange-400 hover:underline"
              >
                {isOpen ? 'Hide Full Package Details ▲' : 'Inspect Full Evidence, Risks, Validation & Rollback ▼'}
              </button>

              {isOpen && (
                <div className="mt-3 grid grid-cols-1 gap-3 rounded-xl border border-slate-700/70 bg-charcoal-900/80 p-4 text-xs md:grid-cols-2">
                  <div>
                    <div className="font-semibold text-orange-300">Evidence References ({(pj.evidence_references || []).length})</div>
                    <ul className="mt-1 space-y-1 text-slate-300">
                      {(pj.evidence_references || []).map((ev) => (
                        <li key={ev.evidence_id}>
                          <span className="font-mono text-orange-300">{ev.evidence_id}</span> [{ev.source_type}] — {ev.summary}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="font-semibold text-amber-300">Potential Risks ({pj.risk_severity || 'MEDIUM'})</div>
                    <ul className="mt-1 space-y-1 text-slate-300">
                      {(pj.risks || pj.technical_risks || []).map((r, i) => (
                        <li key={i}>• {r}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="font-semibold text-emerald-300">Validation Plan</div>
                    <ul className="mt-1 space-y-1 text-slate-300">
                      {(pj.validation_plan || pj.validation_procedure || []).map((v, i) => (
                        <li key={i}>✓ {v}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="font-semibold text-rose-300">Rollback Plan</div>
                    <ul className="mt-1 space-y-1 text-slate-300">
                      {(pj.rollback_plan || pj.rollback_procedure || []).map((rb, i) => (
                        <li key={i}>↺ {rb}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-800 pt-3">
                <button
                  onClick={() => submitDecision(pkg.package_id, 'APPROVE')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500/20 px-3 py-1.5 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-500/45 hover:bg-emerald-500/30"
                >
                  <Check className="h-3.5 w-3.5" />
                  Approve Recommendation (Record Only)
                </button>
                <button
                  onClick={() => submitDecision(pkg.package_id, 'REJECT')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-rose-500/20 px-3 py-1.5 text-xs font-semibold text-rose-300 ring-1 ring-rose-500/45 hover:bg-rose-500/30"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Reject Recommendation
                </button>
                <button
                  onClick={() => submitDecision(pkg.package_id, 'REQUEST_MORE_INVESTIGATION')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-300 ring-1 ring-amber-500/45 hover:bg-amber-500/30"
                >
                  <HelpCircle className="h-3.5 w-3.5" />
                  Request More Evidence
                </button>
              </div>

              {(pkg.decisions || []).length > 0 && (
                <div className="mt-3 space-y-1.5 rounded-lg bg-charcoal-900/90 p-3 text-xs">
                  <div className="font-semibold text-slate-400">Recorded Reviewer Decisions:</div>
                  {pkg.decisions.map((d) => (
                    <div key={d.decision_id} className="flex flex-wrap items-center justify-between gap-2 text-slate-200">
                      <span>
                        <strong>{d.engineer_id}</strong> ({d.reviewer_role}) → <span className="text-orange-300">{d.decision}</span> · {d.comments}
                      </span>
                      <span className="font-mono text-[11px] text-emerald-300">
                        {d.decided_at?.slice(0, 19)} · executed_remediation={String(d.executed_remediation)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </GlassCard>
          );
        })}
      </div>
    </div>
  );
}

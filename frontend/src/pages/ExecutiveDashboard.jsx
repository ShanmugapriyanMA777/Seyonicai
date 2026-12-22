import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Database,
  FileCheck2,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { GlassCard, PageHeader, SeverityBadge, SimulatedBadge, StatTile, StatusPill } from '../components/SharedUI';
import { useSeyonex } from '../context/SeyonexContext';

const PIE_COLORS = ['#fb7185', '#f59e0b', '#22d3ee', '#94a3b8'];

export default function ExecutiveDashboard() {
  const { overview, incidentDetail, loading } = useSeyonex();

  if (loading || !overview) {
    return <div className="p-8 text-sm text-cyan-300">Loading SEYONEX Executive Intelligence...</div>;
  }

  const s = overview.summary || {};
  const sevData = Object.entries(overview.severity_breakdown || {}).map(([name, value]) => ({ name, value }));
  const domainData = Object.entries(overview.domain_breakdown || {}).map(([name, count]) => ({
    name: name.replace(/_/g, ' '),
    count,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Command Dashboard"
        subtitle="Autonomous Incident Intelligence, Provenance-Verified Diagnosis & Read-Only Advisory Posture"
        actions={
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300">
            <ShieldCheck className="h-4 w-4" />
            Read-Only Guardrails Active · 0 Prod Mutations
          </span>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile
          label="Active Incidents"
          value={s.active_incidents ?? 0}
          subtext={`${s.total_incidents ?? 0} total investigated`}
          icon={AlertTriangle}
          accent="amber"
        />
        <StatTile
          label="False Alarms Filtered"
          value={s.false_alarms_filtered ?? 0}
          subtext={`${s.total_anomalies ?? 0} total ML anomaly checks`}
          icon={Activity}
          accent="cyan"
        />
        <StatTile
          label="Calibrated Confidence"
          value={`${((s.average_confidence ?? 0) * 100).toFixed(1)}%`}
          subtext={`${s.evidence_records_collected ?? 0} verified evidence items`}
          icon={Cpu}
          accent="emerald"
        />
        <StatTile
          label="Approval Queue"
          value={s.pending_approvals ?? 0}
          subtext={`${s.audit_events_recorded ?? 0} read-only audit events`}
          icon={FileCheck2}
          accent="rose"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
              Failure Domain Distribution
            </h2>
            <span className="text-xs text-slate-400">Dynamic classifier (no hardcoded incident rules)</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={domainData}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#070e23', border: '1px solid #22d3ee', borderRadius: 8 }}
                />
                <Bar dataKey="count" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Severity Breakdown
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={sevData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={80} paddingAngle={3}>
                  {sevData.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#070e23', border: '1px solid #22d3ee', borderRadius: 8 }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* Active Selected Incident Snapshot + Recent Incidents */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
              Recent Autonomous Investigations
            </h2>
            <Link to="/investigations" className="text-xs font-medium text-cyan-300 hover:underline">
              Open Workspace →
            </Link>
          </div>
          <div className="space-y-2.5">
            {(overview.recent_incidents || []).map((inc) => (
              <div
                key={inc.incident_id}
                className="flex items-center justify-between rounded-lg border border-cyan-400/15 bg-navy-900/70 px-3.5 py-2.5"
              >
                <div className="min-w-0 pr-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-cyan-300">{inc.incident_id}</span>
                    <SimulatedBadge isSimulated={inc.is_simulated} />
                  </div>
                  <div className="truncate text-sm font-medium text-white">{inc.title}</div>
                  <div className="text-xs text-slate-400">{inc.failure_domain}</div>
                </div>
                <div className="flex flex-col items-end gap-1">
                  <SeverityBadge severity={inc.severity} />
                  <StatusPill status={inc.status} />
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
              Active Incident Root-Cause & Approval Snapshot
            </h2>
            <Link to="/approvals" className="text-xs font-medium text-cyan-300 hover:underline">
              Approval Queue →
            </Link>
          </div>
          {incidentDetail ? (
            <div className="space-y-3 text-xs">
              <div className="rounded-lg border border-cyan-400/20 bg-navy-900/80 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-cyan-300">{incidentDetail.incident.incident_id}</span>
                  <StatusPill status={incidentDetail.diagnosis?.status || 'PENDING'} />
                </div>
                <p className="mt-2 text-sm font-medium text-white">
                  {incidentDetail.diagnosis?.probable_root_cause}
                </p>
                <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-300">
                  <span>
                    Confidence:{' '}
                    <strong className="text-cyan-300">
                      {((incidentDetail.confidence?.overall_score || 0) * 100).toFixed(1)}% (
                      {incidentDetail.confidence?.classification})
                    </strong>
                  </span>
                  <span>·</span>
                  <span>Evidence Items: {incidentDetail.evidence?.length || 0}</span>
                </div>
              </div>

              <div className="rounded-lg border border-emerald-400/20 bg-emerald-500/5 p-3">
                <div className="flex items-center gap-1.5 font-semibold text-emerald-300">
                  <CheckCircle2 className="h-4 w-4" />
                  Advisory Recommendation (Non-Executable)
                </div>
                <p className="mt-1 text-slate-200">
                  {incidentDetail.latest_investigation?.remediation_advisory?.recommendation ||
                    'Run Level 02 investigation to generate advisory.'}
                </p>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Select an incident to inspect summary.</p>
          )}
        </GlassCard>
      </div>
    </div>
  );
}

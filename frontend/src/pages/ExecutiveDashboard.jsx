import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  FileCheck2,
  FilePlus2,
  ShieldCheck,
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

const SEV_COLORS = {
  CRITICAL: '#ef4444',
  HIGH: '#f97316',
  MEDIUM: '#f59e0b',
  LOW: '#10b981',
};

export default function ExecutiveDashboard() {
  const { overview, incidentDetail, loading } = useSeyonex();
  const navigate = useNavigate();

  if (loading || !overview) {
    return <div className="p-8 text-sm text-orange-300">Loading SEYONEX AI Command Center...</div>;
  }

  const s = overview.summary || {};
  const sevData = Object.entries(overview.severity_breakdown || {}).map(([name, value]) => ({ name, value }));
  const domainData = Object.entries(overview.domain_breakdown || {}).map(([name, count]) => ({
    name: name.replace(/_/g, ' '),
    count,
  }));
  const sysHealth = overview.system_health || {};
  const agents = overview.agent_execution_status || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Command Center"
        subtitle="From Signal to Root Cause. From Diagnosis to Approved Action."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-300">
              <ShieldCheck className="h-4 w-4" />
              Read-Only Enforced · 0 Executions
            </span>
            <button
              onClick={() => navigate('/intake')}
              className="inline-flex items-center gap-2 rounded-lg bg-orange-500 px-4 py-2 text-xs font-bold text-white shadow-orangeGlow transition hover:bg-orange-400"
            >
              <FilePlus2 className="h-4 w-4" />
              START NEW INVESTIGATION
            </button>
          </div>
        }
      />

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-6">
        <StatTile
          label="Total Investigated"
          value={s.total_incidents ?? 0}
          subtext={`${s.total_investigations ?? 0} LangGraph runs`}
          icon={Cpu}
          accent="orange"
        />
        <StatTile
          label="Active Incidents"
          value={s.active_incidents ?? 0}
          subtext="Open or awaiting review"
          icon={AlertTriangle}
          accent="amber"
        />
        <StatTile
          label="Critical Incidents"
          value={s.critical_incidents ?? 0}
          subtext="Immediate attention"
          icon={AlertOctagon}
          accent="red"
        />
        <StatTile
          label="Awaiting Approval"
          value={s.pending_approvals ?? 0}
          subtext="Human gate enforced"
          icon={FileCheck2}
          accent="orange"
        />
        <StatTile
          label="False Alarms"
          value={s.false_alarms_filtered ?? 0}
          subtext={`${s.total_anomalies ?? 0} ML checks`}
          icon={Activity}
          accent="emerald"
        />
        <StatTile
          label="Avg Duration (Measured)"
          value={s.avg_investigation_duration_ms != null ? `${s.avg_investigation_duration_ms} ms` : 'Not yet measured'}
          subtext={`Avg conf ${((s.average_confidence ?? 0) * 100).toFixed(1)}%`}
          icon={Clock}
          accent="slate"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
              Failure Domain Distribution
            </h2>
            <span className="text-xs text-slate-400">Evidence-driven dynamic classifier</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={domainData}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #f97316', borderRadius: 8 }} />
                <Bar dataKey="count" fill="#f97316" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-orange-400">
            Incident Severity Distribution
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={sevData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={80} paddingAngle={3}>
                  {sevData.map((entry, i) => (
                    <Cell key={i} fill={SEV_COLORS[entry.name] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #f97316', borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>
      </div>

      {/* System Health & Agent Execution Status */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard>
          <div className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-orange-400">
            <Database className="h-4 w-4" />
            System Health
          </div>
          <div className="space-y-2.5 text-xs">
            <div className="flex items-center justify-between rounded-lg bg-charcoal-800/80 px-3 py-2">
              <span className="text-slate-300">FastAPI Orchestrator</span>
              <StatusPill status={sysHealth.api || 'HEALTHY'} />
            </div>
            <div className="flex items-center justify-between rounded-lg bg-charcoal-800/80 px-3 py-2">
              <span className="text-slate-300">Database ({sysHealth.database?.dialect || 'postgres'})</span>
              <StatusPill status={sysHealth.database?.status || 'HEALTHY'} />
            </div>
            <div className="flex items-center justify-between rounded-lg bg-charcoal-800/80 px-3 py-2">
              <span className="text-slate-300">pgvector Extension</span>
              <StatusPill status={sysHealth.database?.pgvector_enabled ? 'ACTIVE' : 'FALLBACK'} />
            </div>
            <div className="flex items-center justify-between rounded-lg bg-charcoal-800/80 px-3 py-2">
              <span className="text-slate-300">Autonomous Execution</span>
              <span className="font-mono font-bold text-emerald-300">DISABLED (false)</span>
            </div>
          </div>
        </GlassCard>

        <GlassCard className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-orange-400">
              <Bot className="h-4 w-4" />
              Ten-Agent Execution Status
            </div>
            <Link to="/agents" className="text-xs font-medium text-orange-400 hover:underline">
              Agent Telemetry →
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {agents.map((ag) => (
              <div
                key={ag.agent_name}
                className="flex items-center justify-between rounded-lg border border-slate-700/60 bg-charcoal-800/70 px-3 py-2 text-xs"
              >
                <div className="min-w-0 pr-2">
                  <div className="truncate font-semibold text-white">{ag.agent_name}</div>
                  <div className="text-[11px] text-slate-400">
                    {ag.runs} runs · {ag.duration_ms} ms
                  </div>
                </div>
                <StatusPill status={ag.status} />
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Recent Incident Activity & Active Snapshot */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
              Recent Incident Activity
            </h2>
            <Link to="/investigations" className="text-xs font-medium text-orange-400 hover:underline">
              Open Workspace →
            </Link>
          </div>
          <div className="space-y-2.5">
            {(overview.recent_incidents || []).map((inc) => (
              <div
                key={inc.incident_id}
                className="flex items-center justify-between rounded-lg border border-slate-700/60 bg-charcoal-800/70 px-3.5 py-2.5"
              >
                <div className="min-w-0 pr-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-orange-300">{inc.incident_id}</span>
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
            <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
              Active Incident Root Cause &amp; Advisory Snapshot
            </h2>
            <Link to="/approvals" className="text-xs font-medium text-orange-400 hover:underline">
              Approval Center →
            </Link>
          </div>
          {incidentDetail ? (
            <div className="space-y-3 text-xs">
              <div className="rounded-lg border border-slate-700/70 bg-charcoal-800/80 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-orange-300">{incidentDetail.incident.incident_id}</span>
                  <StatusPill status={incidentDetail.diagnosis?.status || 'PENDING'} />
                </div>
                <p className="mt-2 text-sm font-medium text-white">
                  {incidentDetail.diagnosis?.probable_root_cause}
                </p>
                <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-300">
                  <span>
                    Confidence:{' '}
                    <strong className="text-orange-300">
                      {((incidentDetail.confidence?.overall_score || 0) * 100).toFixed(1)}% (
                      {incidentDetail.confidence?.classification})
                    </strong>
                  </span>
                  <span>·</span>
                  <span>Evidence Records: {incidentDetail.evidence?.length || 0}</span>
                </div>
              </div>

              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3">
                <div className="flex items-center gap-1.5 font-semibold text-emerald-300">
                  <CheckCircle2 className="h-4 w-4" />
                  Recommended Action (execution_permitted = false)
                </div>
                <p className="mt-1 text-slate-200">
                  {incidentDetail.latest_investigation?.remediation_advisory?.recommended_action ||
                    incidentDetail.latest_investigation?.remediation_advisory?.recommendation ||
                    'Run Level 2 investigation to generate advisory.'}
                </p>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Select an incident to inspect its snapshot.</p>
          )}
        </GlassCard>
      </div>
    </div>
  );
}

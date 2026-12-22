import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  AlertOctagon,
  Bot,
  CheckSquare,
  Clock,
  Cpu,
  Database,
  FileText,
  GitBranch,
  LayoutDashboard,
  Lock,
  Menu,
  Network,
  Play,
  Radar,
  Search,
  ShieldAlert,
  Swords,
  Wrench,
  X,
} from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';

const NAV_GROUPS = [
  {
    label: 'Command & Detection',
    items: [
      { to: '/', label: 'Executive Dashboard', icon: LayoutDashboard },
      { to: '/monitoring', label: 'Live Monitoring', icon: Activity },
      { to: '/anomalies', label: 'Incident Detection Center', icon: Radar },
    ],
  },
  {
    label: 'Autonomous Investigation',
    items: [
      { to: '/investigations', label: 'Investigation Workspace', icon: Search },
      { to: '/root-cause', label: 'Root Cause Analysis', icon: Cpu },
      { to: '/agents', label: 'Agent Activity Center', icon: Bot },
    ],
  },
  {
    label: 'Intelligence Features',
    items: [
      { to: '/time-machine', label: 'Incident Time Machine', icon: Clock },
      { to: '/evidence-dna', label: 'Evidence DNA Graph', icon: Network },
      { to: '/hypothesis-tournament', label: 'Hypothesis Tournament', icon: Swords },
      { to: '/propagation-map', label: 'Failure Propagation Map', icon: GitBranch },
    ],
  },
  {
    label: 'Advisory & Governance',
    items: [
      { to: '/remediation', label: 'Remediation Advisory', icon: Wrench },
      { to: '/approvals', label: 'Approval Management', icon: CheckSquare },
      { to: '/reports', label: 'Investigation Reports', icon: FileText },
      { to: '/security', label: 'Security & Audit Center', icon: ShieldAlert },
      { to: '/data-sources', label: 'Data Source Integration', icon: Database },
    ],
  },
];

export default function Layout({ children }) {
  const {
    incidents,
    selectedIncidentId,
    setSelectedIncidentId,
    scenarios,
    wsStatus,
    investigating,
    runInvestigation,
  } = useSeyonex();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [triggerOpen, setTriggerOpen] = useState(false);
  const [selectedScenario, setSelectedScenario] = useState('schema_contract_mismatch');
  const [selectedLevel, setSelectedLevel] = useState('LEVEL_02');

  const allScenarios = [
    ...(scenarios.standard_scenarios || []),
    ...(scenarios.unseen_scenarios || []),
  ];

  const handleRunScenario = async () => {
    await runInvestigation({
      scenario_key: selectedScenario,
      level: selectedLevel,
      actor: 'sre.lead',
      role: 'SRE_APPROVER',
    });
    setTriggerOpen(false);
  };

  return (
    <div className="flex min-h-screen bg-navy-950 text-white">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-cyan-400/15 bg-navy-900/95 backdrop-blur-xl transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between border-b border-cyan-400/15 px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-400/40 bg-cyan-400/15 text-cyan-300 shadow-cyanGlow">
              <AlertOctagon className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-bold tracking-wider text-white">SEYONEX AI</div>
              <div className="text-[11px] font-medium text-cyan-300/90">INCIDENT INTELLIGENCE</div>
            </div>
          </div>
          <button className="lg:hidden" onClick={() => setSidebarOpen(false)}>
            <X className="h-5 w-5 text-slate-400" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-widest text-slate-400">
                {group.label}
              </div>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === '/'}
                      onClick={() => setSidebarOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-all ${
                          isActive
                            ? 'border border-cyan-400/35 bg-cyan-400/15 text-cyan-200 shadow-cyanGlow'
                            : 'text-slate-300 hover:bg-navy-800/80 hover:text-white'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0 text-cyan-400" />
                      <span className="truncate">{item.label}</span>
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-cyan-400/15 p-3">
          <div className="rounded-lg border border-emerald-400/25 bg-emerald-500/10 px-3 py-2 text-xs">
            <div className="flex items-center gap-2 font-semibold text-emerald-300">
              <Lock className="h-3.5 w-3.5" />
              STRICT READ-ONLY MODE
            </div>
            <div className="mt-0.5 text-[11px] text-slate-400">
              Advisory only · Zero prod mutations
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-cyan-400/15 bg-navy-900/85 px-4 py-3 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-cyan-400/20 p-2 text-slate-300 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-slate-400">Active Incident:</span>
              <select
                value={selectedIncidentId || ''}
                onChange={(e) => setSelectedIncidentId(e.target.value)}
                className="max-w-[260px] rounded-lg border border-cyan-400/25 bg-navy-800 px-3 py-1.5 text-xs font-medium text-white focus:border-cyan-400 focus:outline-none"
              >
                {incidents.map((inc) => (
                  <option key={inc.incident_id} value={inc.incident_id}>
                    {inc.incident_id} — {inc.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 rounded-full border border-cyan-400/20 bg-navy-800/80 px-3 py-1 text-xs sm:flex">
              <span
                className={`h-2 w-2 rounded-full ${
                  wsStatus === 'CONNECTED' ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                }`}
              />
              <span className="text-slate-300">WS: {wsStatus}</span>
            </div>

            <button
              onClick={() => setTriggerOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-cyan-400 px-3.5 py-1.5 text-xs font-semibold text-navy-950 transition hover:bg-cyan-300"
            >
              <Play className="h-3.5 w-3.5" />
              Investigate Signal
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6">{children}</main>
      </div>

      {/* Trigger Investigation Modal */}
      {triggerOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="glass-panel w-full max-w-lg rounded-2xl p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-white">Trigger Autonomous Investigation</h2>
              <button onClick={() => setTriggerOpen(false)}>
                <X className="h-5 w-5 text-slate-400 hover:text-white" />
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Select a synthetic [SIMULATED] telemetry scenario (including unseen evaluation incidents) to run through the 10-agent LangGraph pipeline.
            </p>

            <div className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300">Simulated Telemetry Scenario</label>
                <select
                  value={selectedScenario}
                  onChange={(e) => setSelectedScenario(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-cyan-400/25 bg-navy-900 px-3 py-2 text-sm text-white"
                >
                  {allScenarios.map((s) => (
                    <option key={s.scenario_key} value={s.scenario_key}>
                      {s.is_unseen_eval ? '[UNSEEN] ' : '[STD] '}
                      {s.title} ({s.primary_service})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300">Execution Depth</label>
                <select
                  value={selectedLevel}
                  onChange={(e) => setSelectedLevel(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-cyan-400/25 bg-navy-900 px-3 py-2 text-sm text-white"
                >
                  <option value="LEVEL_02">LEVEL 01 + LEVEL 02 (Full Diagnosis + Approval Package)</option>
                  <option value="LEVEL_01">LEVEL 01 ONLY (Detection + Root Cause Diagnosis)</option>
                </select>
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setTriggerOpen(false)}
                className="rounded-lg border border-slate-600 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-navy-800"
              >
                Cancel
              </button>
              <button
                disabled={investigating}
                onClick={handleRunScenario}
                className="inline-flex items-center gap-2 rounded-lg bg-cyan-400 px-4 py-2 text-xs font-bold text-navy-950 hover:bg-cyan-300 disabled:opacity-60"
              >
                <Play className="h-3.5 w-3.5" />
                {investigating ? 'Running LangGraph Agents...' : 'Launch Investigation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

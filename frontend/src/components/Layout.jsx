import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bot,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Clock,
  Cpu,
  FilePlus2,
  FileText,
  GitBranch,
  LayoutDashboard,
  Lock,
  Menu,
  Network,
  Play,
  Radar,
  Search,
  Settings,
  ShieldAlert,
  Swords,
  Wrench,
  X,
} from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';

const NAV_GROUPS = [
  {
    label: 'Command & Intake',
    items: [
      { to: '/', label: 'Command Center', icon: LayoutDashboard },
      { to: '/intake', label: 'Incident Intake', icon: FilePlus2 },
      { to: '/investigations', label: 'Investigations', icon: Search },
    ],
  },
  {
    label: 'Forensic Intelligence',
    items: [
      { to: '/time-machine', label: 'Incident Time Machine', icon: Clock },
      { to: '/evidence-dna', label: 'Evidence DNA', icon: Network },
      { to: '/hypothesis-tournament', label: 'Hypothesis Tournament', icon: Swords },
      { to: '/propagation-map', label: 'Failure Propagation', icon: GitBranch },
      { to: '/root-cause', label: 'Root Cause Analysis', icon: Cpu },
    ],
  },
  {
    label: 'Level 2 Advisory & Governance',
    items: [
      { to: '/remediation', label: 'Remediation Advisor', icon: Wrench },
      { to: '/approvals', label: 'Approval Center', icon: CheckSquare },
      { to: '/audit', label: 'Audit Center', icon: ShieldAlert },
      { to: '/settings', label: 'System Settings', icon: Settings },
    ],
  },
  {
    label: 'Telemetry & Reports',
    items: [
      { to: '/monitoring', label: 'Live Telemetry', icon: Activity },
      { to: '/anomalies', label: 'ML Anomaly Detector', icon: Radar },
      { to: '/agents', label: 'Agent Telemetry', icon: Bot },
      { to: '/reports', label: 'Export Reports', icon: FileText },
    ],
  },
];

function SeyonexLogo({ collapsed }) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-orange-500/45 bg-orange-500/15 shadow-orangeGlow">
        <svg viewBox="0 0 24 24" className="h-5 w-5 text-orange-400" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 2L3 7v10l9 5 9-5V7l-9-5z" />
          <circle cx="12" cy="12" r="3" fill="currentColor" />
          <path d="M12 5v4M12 15v4M5.5 8.5l3.5 2M15 13.5l3.5 2M18.5 8.5l-3.5 2M9 13.5l-3.5 2" />
        </svg>
      </div>
      {!collapsed && (
        <div className="min-w-0">
          <div className="text-sm font-extrabold tracking-wider text-white">SEYONEX AI</div>
          <div className="truncate text-[10px] font-semibold uppercase tracking-widest text-orange-400">
            Team SEYONIC · Read-Only
          </div>
        </div>
      )}
    </div>
  );
}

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
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [triggerOpen, setTriggerOpen] = useState(false);
  const [selectedScenario, setSelectedScenario] = useState('schema_change_failure');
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
    navigate('/investigations');
  };

  return (
    <div className="flex min-h-screen bg-navy-950 text-white">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/65 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Collapsible Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-slate-700/60 bg-charcoal-900/95 backdrop-blur-xl transition-all duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        } ${collapsed ? 'w-20' : 'w-68 lg:w-64'}`}
      >
        <div className="flex items-center justify-between border-b border-slate-700/60 px-4 py-3.5">
          <SeyonexLogo collapsed={collapsed} />
          <button
            onClick={() => setCollapsed((c) => !c)}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden rounded-md border border-slate-700 p-1 text-slate-400 hover:border-orange-500/40 hover:text-white lg:inline-flex"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
          <button className="lg:hidden" onClick={() => setSidebarOpen(false)}>
            <X className="h-5 w-5 text-slate-400" />
          </button>
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              {!collapsed && (
                <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                  {group.label}
                </div>
              )}
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === '/'}
                      onClick={() => setSidebarOpen(false)}
                      title={item.label}
                      className={({ isActive }) =>
                        `flex items-center ${collapsed ? 'justify-center px-2' : 'gap-2.5 px-3'} rounded-lg py-2 text-xs font-medium transition-all ${
                          isActive
                            ? 'border border-orange-500/45 bg-orange-500/15 text-orange-300 shadow-orangeGlow'
                            : 'text-slate-300 hover:bg-navy-800/80 hover:text-white'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0 text-orange-400" />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-slate-700/60 p-3">
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-2 text-xs">
            <div className={`flex items-center ${collapsed ? 'justify-center' : 'gap-2'} font-semibold text-emerald-300`}>
              <Lock className="h-3.5 w-3.5 shrink-0" />
              {!collapsed && <span>READ-ONLY ENFORCED</span>}
            </div>
            {!collapsed && (
              <div className="mt-0.5 text-[10px] text-slate-400">
                execution_permitted = false
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-slate-700/60 bg-navy-900/90 px-4 py-3 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-700 p-2 text-slate-300 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-slate-400">Active Incident:</span>
              <select
                value={selectedIncidentId || ''}
                onChange={(e) => setSelectedIncidentId(e.target.value)}
                className="max-w-[280px] rounded-lg border border-slate-600/70 bg-charcoal-800 px-3 py-1.5 text-xs font-medium text-white focus:border-orange-500 focus:outline-none"
              >
                {incidents.map((inc) => (
                  <option key={inc.incident_id} value={inc.incident_id}>
                    {inc.incident_id} — {inc.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <div className="hidden items-center gap-2 rounded-full border border-slate-700 bg-charcoal-800 px-3 py-1 text-xs sm:flex">
              <span
                className={`h-2 w-2 rounded-full ${
                  wsStatus === 'CONNECTED' ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                }`}
              />
              <span className="text-slate-300">Live WS: {wsStatus}</span>
            </div>

            <button
              onClick={() => setTriggerOpen(true)}
              className="hidden items-center gap-1.5 rounded-lg border border-slate-600 bg-charcoal-800 px-3 py-1.5 text-xs font-semibold text-slate-200 transition hover:border-orange-500/50 hover:text-white sm:inline-flex"
            >
              <Play className="h-3.5 w-3.5 text-orange-400" />
              Quick Demo
            </button>

            <button
              onClick={() => navigate('/intake')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-orange-500 px-3.5 py-1.5 text-xs font-bold text-white transition hover:bg-orange-400"
            >
              <FilePlus2 className="h-3.5 w-3.5" />
              START NEW INVESTIGATION
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6">{children}</main>

        <footer className="border-t border-slate-800 bg-charcoal-950/70 px-6 py-2.5 text-[11px] text-slate-400 flex flex-wrap items-center justify-between gap-2">
          <span>SEYONEX AI — From Signal to Root Cause. From Diagnosis to Approved Action.</span>
          <span>Team SEYONIC · KIRUTHIKA S &amp; SHANMUGAPRIYAN M A · Zero Autonomous Control</span>
        </footer>
      </div>

      {/* Quick Scenario Modal */}
      {triggerOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="glass-panel w-full max-w-lg rounded-2xl p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-white">Launch Scenario Investigation</h2>
              <button onClick={() => setTriggerOpen(false)}>
                <X className="h-5 w-5 text-slate-400 hover:text-white" />
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Select any simulated scenario (including the Primary Schema Change Demo) to run through the 10-agent LangGraph workflow.
            </p>

            <div className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300">Scenario Fixture [SIMULATED]</label>
                <select
                  value={selectedScenario}
                  onChange={(e) => setSelectedScenario(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none"
                >
                  {allScenarios.map((s) => (
                    <option key={s.scenario_key} value={s.scenario_key}>
                      {s.is_unseen_eval ? '[UNSEEN] ' : s.category === 'primary_demo' ? '[PRIMARY DEMO] ' : '[STD] '}
                      {s.title} ({s.primary_service})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300">Investigation Depth</label>
                <select
                  value={selectedLevel}
                  onChange={(e) => setSelectedLevel(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-sm text-white focus:border-orange-500 focus:outline-none"
                >
                  <option value="LEVEL_02">LEVEL 1 + LEVEL 2 (Full Diagnosis + Advisory + Approval Package)</option>
                  <option value="LEVEL_01">LEVEL 1 ONLY (Detection + Evidence-Verified Diagnosis)</option>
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
                className="inline-flex items-center gap-2 rounded-lg bg-orange-500 px-4 py-2 text-xs font-bold text-white hover:bg-orange-400 disabled:opacity-60"
              >
                <Play className="h-3.5 w-3.5" />
                {investigating ? 'Running 10 Agents...' : 'Run Investigation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

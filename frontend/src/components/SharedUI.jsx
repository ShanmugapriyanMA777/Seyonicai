import React from 'react';
import { motion } from 'framer-motion';
import { ShieldCheck, Sparkles, AlertTriangle } from 'lucide-react';

export function GlassCard({ children, className = '', hover = false }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22 }}
      className={`glass-panel rounded-xl p-5 ${hover ? 'glass-panel-hover transition-all duration-200' : ''} ${className}`}
    >
      {children}
    </motion.div>
  );
}

export function StatTile({ label, value, subtext, icon: Icon, accent = 'cyan' }) {
  const accentMap = {
    cyan: 'text-cyan-300 border-cyan-400/25 bg-cyan-400/10',
    emerald: 'text-emerald-300 border-emerald-400/25 bg-emerald-400/10',
    amber: 'text-amber-300 border-amber-400/25 bg-amber-400/10',
    rose: 'text-rose-300 border-rose-400/25 bg-rose-400/10',
  };
  return (
    <GlassCard hover>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-white">{value}</p>
          {subtext && <p className="mt-1 text-xs text-slate-400">{subtext}</p>}
        </div>
        {Icon && (
          <div className={`rounded-lg border p-2.5 ${accentMap[accent] || accentMap.cyan}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </GlassCard>
  );
}

export function SeverityBadge({ severity }) {
  const styles = {
    CRITICAL: 'bg-rose-500/20 text-rose-300 border-rose-500/40',
    HIGH: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
    MEDIUM: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40',
    LOW: 'bg-slate-500/20 text-slate-300 border-slate-500/40',
  };
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles[severity] || styles.MEDIUM}`}>
      {severity || 'MEDIUM'}
    </span>
  );
}

export function StatusPill({ status }) {
  const s = String(status || '').toUpperCase();
  let cls = 'bg-cyan-500/15 text-cyan-300 border-cyan-400/30';
  if (s.includes('APPROV') && !s.includes('AWAIT') && !s.includes('PENDING')) {
    cls = 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40';
  } else if (s.includes('REJECT') || s.includes('FAILED') || s.includes('INCONCLUSIVE')) {
    cls = 'bg-rose-500/20 text-rose-300 border-rose-400/40';
  } else if (s.includes('AWAIT') || s.includes('PENDING') || s.includes('MORE')) {
    cls = 'bg-amber-500/20 text-amber-300 border-amber-400/40';
  }
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${cls}`}>
      {status}
    </span>
  );
}

export function SimulatedBadge({ isSimulated }) {
  return isSimulated ? (
    <span className="inline-flex items-center gap-1 rounded border border-amber-400/30 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
      <Sparkles className="h-3 w-3" />
      SIMULATED
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 rounded border border-emerald-400/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
      <ShieldCheck className="h-3 w-3" />
      READ-ONLY LIVE
    </span>
  );
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-col justify-between gap-4 border-b border-cyan-400/15 pb-4 md:flex-row md:items-center">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-400">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function EmptyState({ title, description }) {
  return (
    <GlassCard className="py-12 text-center">
      <AlertTriangle className="mx-auto h-10 w-10 text-cyan-400/70" />
      <h3 className="mt-3 text-base font-semibold text-white">{title}</h3>
      <p className="mt-1 text-sm text-slate-400">{description}</p>
    </GlassCard>
  );
}

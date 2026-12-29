import React, { useState } from 'react';
import { Activity, AlertCircle, Clock, Database, GitCommit, Radio } from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function IncidentTimeMachine() {
  const { incidentDetail } = useSeyonex();
  const [selectedEvent, setSelectedEvent] = useState(null);

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to reconstruct its chronological timeline." />;
  }

  const events = incidentDetail.latest_investigation?.timeline_events || [];

  const getIcon = (cat) => {
    if (cat === 'SCHEMA_CHANGE' || cat === 'CONFIG_CHANGE' || cat === 'DEPLOYMENT') {
      return <GitCommit className="h-4 w-4 text-orange-400" />;
    }
    if (cat === 'INITIAL_SIGNAL') {
      return <Radio className="h-4 w-4 text-amber-400" />;
    }
    if (cat === 'METRIC_SPIKE') {
      return <Activity className="h-4 w-4 text-rose-400" />;
    }
    if (cat === 'DOWNSTREAM_IMPACT') {
      return <Database className="h-4 w-4 text-amber-300" />;
    }
    return <AlertCircle className="h-4 w-4 text-rose-400" />;
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Time Machine"
        subtitle="Chronological reconstruction from initial change & earliest abnormal event to downstream impact"
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <div className="relative space-y-4 border-l-2 border-orange-500/35 pl-6">
            {events.map((evt, idx) => (
              <button
                key={idx}
                onClick={() => setSelectedEvent(evt)}
                className={`block w-full rounded-xl border p-3.5 text-left transition ${
                  selectedEvent?.evidence_id === evt.evidence_id && selectedEvent?.timestamp === evt.timestamp
                    ? 'border-orange-500 bg-orange-500/15 shadow-orangeGlow'
                    : 'border-slate-700/70 bg-charcoal-800/80 hover:border-orange-500/45'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {getIcon(evt.category)}
                    <span className="font-mono text-xs font-bold text-orange-300">{evt.category}</span>
                    <span className="font-mono text-[11px] text-slate-400">{evt.evidence_id}</span>
                  </div>
                  <StatusPill status={evt.causation_status} />
                </div>
                <p className="mt-2 text-sm text-white">{evt.summary}</p>
                <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                  <Clock className="h-3 w-3" />
                  <span>{evt.timestamp}</span>
                  <span>·</span>
                  <span>Ref: {evt.reference_id}</span>
                  {evt.relationship && (
                    <>
                      <span>·</span>
                      <span className="text-slate-300">{evt.relationship}</span>
                    </>
                  )}
                </div>
              </button>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
            Timeline Event Inspector
          </h2>
          {selectedEvent ? (
            <div className="mt-4 space-y-3 text-xs">
              <div className="rounded-lg border border-slate-700 bg-charcoal-800 p-3.5">
                <div className="font-mono text-orange-300">{selectedEvent.evidence_id}</div>
                <div className="mt-1 font-semibold text-white">{selectedEvent.category}</div>
                <p className="mt-2 text-slate-200">{selectedEvent.summary}</p>
              </div>
              <div className="rounded-lg border border-amber-500/35 bg-amber-500/10 p-3 text-amber-200">
                <strong>Causal Guardrail:</strong> {selectedEvent.note}
              </div>
              <div className="space-y-1 font-mono text-[11px] text-slate-400">
                <div>Service: {selectedEvent.service_name}</div>
                <div>Source Ref: {selectedEvent.reference_id}</div>
                <div>Timestamp: {selectedEvent.timestamp}</div>
                {selectedEvent.content_hash && <div>SHA-256: {selectedEvent.content_hash.slice(0, 24)}...</div>}
              </div>
            </div>
          ) : (
            <p className="mt-4 text-xs text-slate-400">
              Click any chronological event on the timeline to inspect source evidence, relationships, and causal notes.
            </p>
          )}
        </GlassCard>
      </div>
    </div>
  );
}

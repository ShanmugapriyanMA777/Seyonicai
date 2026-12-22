import React, { useState } from 'react';
import { Clock, AlertCircle, GitCommit } from 'lucide-react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function IncidentTimeMachine() {
  const { incidentDetail } = useSeyonex();
  const [selectedEvent, setSelectedEvent] = useState(null);

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to reconstruct its chronological timeline." />;
  }

  const events = incidentDetail.latest_investigation?.timeline_events || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Time Machine"
        subtitle="Interactive chronological reconstruction — correlation is explicitly distinguished from causation"
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <div className="relative space-y-4 border-l-2 border-cyan-400/30 pl-6">
            {events.map((evt, idx) => (
              <button
                key={idx}
                onClick={() => setSelectedEvent(evt)}
                className={`block w-full rounded-xl border p-3.5 text-left transition ${
                  selectedEvent?.evidence_id === evt.evidence_id
                    ? 'border-cyan-400 bg-cyan-400/10'
                    : 'border-slate-800 bg-navy-900/75 hover:border-cyan-400/40'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {evt.category === 'CONFIG_CHANGE' || evt.category === 'DEPLOYMENT' ? (
                      <GitCommit className="h-4 w-4 text-amber-300" />
                    ) : (
                      <AlertCircle className="h-4 w-4 text-cyan-300" />
                    )}
                    <span className="font-mono text-xs font-bold text-cyan-300">{evt.category}</span>
                    <span className="font-mono text-[11px] text-slate-400">{evt.evidence_id}</span>
                  </div>
                  <StatusPill status={evt.causation_status} />
                </div>
                <p className="mt-2 text-sm text-white">{evt.summary}</p>
                <div className="mt-1.5 flex items-center gap-2 text-[11px] text-slate-400">
                  <Clock className="h-3 w-3" />
                  <span>{evt.timestamp}</span>
                  <span>·</span>
                  <span>Ref: {evt.reference_id}</span>
                </div>
              </button>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Timeline Event Inspector
          </h2>
          {selectedEvent ? (
            <div className="mt-4 space-y-2.5 text-xs">
              <div className="rounded-lg border border-cyan-400/20 bg-navy-900/80 p-3">
                <div className="font-mono text-cyan-300">{selectedEvent.evidence_id}</div>
                <div className="mt-1 font-semibold text-white">{selectedEvent.category}</div>
                <p className="mt-2 text-slate-200">{selectedEvent.summary}</p>
              </div>
              <div className="rounded-lg border border-amber-400/25 bg-amber-500/10 p-3 text-amber-200">
                <strong>Causal Guardrail:</strong> {selectedEvent.note}
              </div>
              <div className="text-slate-400">Source Ref: {selectedEvent.reference_id}</div>
              <div className="text-slate-400">Timestamp: {selectedEvent.timestamp}</div>
            </div>
          ) : (
            <p className="mt-4 text-xs text-slate-400">
              Select any chronological event on the timeline to inspect raw evidence provenance and causal notes.
            </p>
          )}
        </GlassCard>
      </div>
    </div>
  );
}

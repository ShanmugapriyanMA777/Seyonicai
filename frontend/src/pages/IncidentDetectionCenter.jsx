import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { GlassCard, PageHeader, SeverityBadge, SimulatedBadge, StatusPill } from '../components/SharedUI';

export default function IncidentDetectionCenter() {
  const [anomalies, setAnomalies] = useState([]);

  useEffect(() => {
    api.getAnomalies().then((r) => setAnomalies(r.anomalies || []));
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Detection Center"
        subtitle="Hybrid Z-Score, Rolling Average & Scikit-learn Isolation Forest Genuine Incident Classifier"
      />

      <GlassCard>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-cyan-400/20 text-slate-400">
                <th className="py-2.5 pr-4">Anomaly ID</th>
                <th className="py-2.5 pr-4">Service</th>
                <th className="py-2.5 pr-4">Metric</th>
                <th className="py-2.5 pr-4">Observed vs Baseline</th>
                <th className="py-2.5 pr-4">Z-Score</th>
                <th className="py-2.5 pr-4">Isolation Score</th>
                <th className="py-2.5 pr-4">Classification</th>
                <th className="py-2.5 pr-4">Severity</th>
                <th className="py-2.5">Origin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {anomalies.map((a) => (
                <tr key={a.anomaly_id} className="hover:bg-navy-800/40">
                  <td className="py-2.5 pr-4 font-mono text-cyan-300">{a.anomaly_id}</td>
                  <td className="py-2.5 pr-4 font-medium text-white">{a.service_name}</td>
                  <td className="py-2.5 pr-4 text-slate-300">{a.metric_name}</td>
                  <td className="py-2.5 pr-4 font-mono text-slate-200">
                    {a.observed_value} <span className="text-slate-500">/ {a.baseline_mean}</span>
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-cyan-200">{a.z_score}</td>
                  <td className="py-2.5 pr-4 font-mono text-slate-300">{a.isolation_score}</td>
                  <td className="py-2.5 pr-4">
                    <StatusPill status={a.is_genuine_incident ? 'GENUINE_INCIDENT' : 'FALSE_ALARM'} />
                  </td>
                  <td className="py-2.5 pr-4">
                    <SeverityBadge severity={a.severity} />
                  </td>
                  <td className="py-2.5">
                    <SimulatedBadge isSimulated={a.is_simulated} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}

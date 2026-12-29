import React, { useEffect, useState } from 'react';
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, SeverityBadge, SimulatedBadge } from '../components/SharedUI';

export default function LiveMonitoring() {
  const [data, setData] = useState(null);
  const [selectedService, setSelectedService] = useState('');

  const fetchLive = async (svc) => {
    const res = await api.getLiveMonitoring(svc || undefined);
    setData(res);
  };

  useEffect(() => {
    fetchLive(selectedService);
  }, [selectedService]);

  const chartData = (data?.metric_series || []).map((m, idx) => ({
    idx,
    time: m.timestamp ? m.timestamp.slice(11, 19) : String(idx),
    value: m.value,
    baseline: m.baseline_mean,
    metric: m.metric_name,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Live Telemetry Monitoring"
        subtitle={data?.data_origin_notice || 'Real-time read-only observability telemetry stream'}
        actions={
          <div className="flex items-center gap-2">
            <select
              value={selectedService}
              onChange={(e) => setSelectedService(e.target.value)}
              className="rounded-lg border border-cyan-400/25 bg-navy-800 px-3 py-1.5 text-xs text-white"
            >
              <option value="">All Monitored Services</option>
              {(data?.services || []).map((s) => (
                <option key={s.service_name} value={s.service_name}>
                  {s.service_name}
                </option>
              ))}
            </select>
            <button
              onClick={() => fetchLive(selectedService)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-400/30 bg-navy-800 px-3 py-1.5 text-xs text-cyan-300 hover:bg-navy-700"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>
        }
      />

      <GlassCard>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Metric Time-Series vs Baseline
          </h2>
          <SimulatedBadge isSimulated={true} />
        </div>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <XAxis dataKey="time" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" fontSize={11} />
              <Tooltip contentStyle={{ backgroundColor: '#070e23', border: '1px solid #22d3ee' }} />
              <Area type="monotone" dataKey="value" stroke="#f97316" fill="#f97316" fillOpacity={0.2} />
              <Area type="monotone" dataKey="baseline" stroke="#34d399" fill="none" strokeDasharray="4 4" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Monitored Services Fleet
          </h2>
          <div className="space-y-2">
            {(data?.services || []).map((svc) => (
              <div
                key={svc.service_name}
                className="flex items-center justify-between rounded-lg border border-cyan-400/10 bg-navy-900/70 px-3 py-2 text-xs"
              >
                <div>
                  <div className="font-semibold text-white">{svc.service_name}</div>
                  <div className="text-slate-400">{svc.domain}</div>
                </div>
                <div className="flex items-center gap-2">
                  <SimulatedBadge isSimulated={svc.is_simulated} />
                  <span
                    className={`rounded px-2 py-0.5 font-semibold ${
                      svc.health_status === 'DEGRADED'
                        ? 'bg-rose-500/20 text-rose-300'
                        : 'bg-emerald-500/20 text-emerald-300'
                    }`}
                  >
                    {svc.health_status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-300">
            Recent Logs & Change Events
          </h2>
          <div className="max-h-96 space-y-2 overflow-y-auto pr-1">
            {(data?.recent_events || []).map((ev) => (
              <div key={ev.event_id} className="rounded-lg border border-slate-800 bg-navy-900/80 p-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-cyan-300">
                    {ev.service_name} · {ev.event_type}
                  </span>
                  <SeverityBadge severity={ev.severity === 'ERROR' ? 'HIGH' : ev.severity} />
                </div>
                <p className="mt-1 text-slate-200">{ev.message}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}

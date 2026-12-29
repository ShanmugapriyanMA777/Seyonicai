import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, CheckCircle2, FileJson, Play, Send, Upload } from 'lucide-react';
import { api } from '../services/api';
import { useSeyonex } from '../context/SeyonexContext';
import { GlassCard, PageHeader, SeverityBadge } from '../components/SharedUI';

const SAMPLE_JSON_TEMPLATE = {
  title: 'Manual Schema Error on order-etl-validator',
  service_name: 'order-etl-validator',
  metric_name: 'schema_validation_error_rate_pct',
  observed_value: 54.2,
  baseline_mean: 0.2,
  source: 'JSON Signal Upload',
  timestamp: new Date().toISOString(),
  raw_message: "Data contract error: downstream model references stale field 'customer_segment' renamed to 'customer_tier'",
  is_simulated: true,
};

export default function IncidentIntake() {
  const { scenarios, refreshCore, setSelectedIncidentId, loadIncidentDetail } = useSeyonex();
  const navigate = useNavigate();

  const [tab, setTab] = useState('scenario'); // scenario | manual | json
  const [selectedScenario, setSelectedScenario] = useState('schema_change_failure');
  const [level, setLevel] = useState('LEVEL_02');

  // Manual signal state
  const [title, setTitle] = useState('');
  const [serviceName, setServiceName] = useState('customer-etl-pipeline');
  const [metricName, setMetricName] = useState('schema_validation_error_rate_pct');
  const [observedValue, setObservedValue] = useState('62.4');
  const [baselineMean, setBaselineMean] = useState('0.2');
  const [source, setSource] = useState('Manual Signal Entry');
  const [timestamp, setTimestamp] = useState(new Date().toISOString());
  const [rawMessage, setRawMessage] = useState(
    "Data contract violation: field 'customer_segment' missing after upstream schema update to 'customer_tier'"
  );

  // JSON upload state
  const [jsonText, setJsonText] = useState(JSON.stringify(SAMPLE_JSON_TEMPLATE, null, 2));
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const allScenarios = [
    ...(scenarios.standard_scenarios || []),
    ...(scenarios.unseen_scenarios || []),
  ];

  const handleFileUpload = (evt) => {
    const file = evt.target.files?.[0];
    if (!file) return;
    if (file.size > 1_048_576) {
      setErrorMsg('Uploaded JSON exceeds 1 MB safe limit.');
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result));
        setJsonText(JSON.stringify(parsed, null, 2));
        setErrorMsg('');
      } catch {
        setErrorMsg('Invalid JSON file syntax.');
      }
    };
    reader.readAsText(file);
  };

  const handleRunScenario = async () => {
    setErrorMsg('');
    setSubmitting(true);
    try {
      const res = await api.runScenario(selectedScenario, {
        level,
        actor: 'sre.lead',
        role: 'SRE_APPROVER',
      });
      await refreshCore();
      setSelectedIncidentId(res.incident_id);
      await loadIncidentDetail(res.incident_id);
      setSuccessMsg(`Scenario investigated: ${res.incident_id}`);
      navigate('/investigations');
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to launch scenario investigation.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleManualSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');
    if (!serviceName.trim() || !metricName.trim() || Number.isNaN(Number(observedValue))) {
      setErrorMsg('Service name, metric name, and valid numeric observed value are required.');
      return;
    }
    setSubmitting(true);
    try {
      const sig = await api.ingestSignal({
        title: title.trim() || `Inbound Signal on ${serviceName.trim()} (${metricName.trim()})`,
        service_name: serviceName.trim(),
        metric_name: metricName.trim(),
        observed_value: Number(observedValue),
        baseline_mean: Number(baselineMean) || 1.0,
        source: source.trim() || 'Manual Signal Entry',
        timestamp: timestamp.trim() || new Date().toISOString(),
        raw_message: rawMessage.trim(),
        is_simulated: true,
        actor: 'sre.lead',
        role: 'SRE_APPROVER',
      });
      const inc = await api.createIncident({
        signal_id: sig.signal_id,
        title: sig.title,
        summary: rawMessage.trim(),
        service_name: sig.service_name,
        metric_name: sig.metric_name,
        observed_value: sig.observed_value,
        baseline_mean: sig.baseline_mean,
        signal_source: sig.source,
        timestamp: sig.timestamp,
        is_simulated: true,
      });
      const inv = await api.investigateIncident(inc.incident_id, {
        level,
        actor: 'sre.lead',
        role: 'SRE_APPROVER',
      });
      await refreshCore();
      setSelectedIncidentId(inv.incident_id);
      await loadIncidentDetail(inv.incident_id);
      navigate('/investigations');
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Validation or investigation submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleJsonSubmit = async () => {
    setErrorMsg('');
    let parsed;
    try {
      parsed = JSON.parse(jsonText);
    } catch {
      setErrorMsg('Invalid JSON syntax. Please check payload formatting.');
      return;
    }
    if (!parsed.service_name || parsed.observed_value === undefined) {
      setErrorMsg('JSON payload must include "service_name" and numeric "observed_value".');
      return;
    }
    setSubmitting(true);
    try {
      const sig = await api.ingestSignal({
        title: parsed.title || `JSON Signal on ${parsed.service_name}`,
        service_name: String(parsed.service_name),
        metric_name: String(parsed.metric_name || 'error_rate_pct'),
        observed_value: Number(parsed.observed_value),
        baseline_mean: parsed.baseline_mean !== undefined ? Number(parsed.baseline_mean) : 1.0,
        source: String(parsed.source || 'JSON Signal Upload'),
        timestamp: parsed.timestamp || new Date().toISOString(),
        raw_message: String(parsed.raw_message || ''),
        is_simulated: parsed.is_simulated !== false,
      });
      const res = await api.investigateSignal({
        signal_id: sig.signal_id,
        level,
        actor: 'sre.lead',
        role: 'SRE_APPROVER',
      });
      await refreshCore();
      setSelectedIncidentId(res.incident_id);
      await loadIncidentDetail(res.incident_id);
      navigate('/investigations');
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Failed to process uploaded JSON signal.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Intake & Signal Ingestion"
        subtitle="Ingest abnormal signals manually, upload validated JSON payloads, or execute curated incident scenarios"
      />

      {errorMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/45 bg-rose-500/15 px-4 py-3 text-xs text-rose-200">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}
      {successMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/45 bg-emerald-500/15 px-4 py-3 text-xs text-emerald-200">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Mode Switcher */}
      <div className="flex flex-wrap gap-2">
        {[
          { key: 'scenario', label: 'Sample Scenario Registry (19 Scenarios)' },
          { key: 'manual', label: 'Manual Signal Entry' },
          { key: 'json', label: 'JSON Signal Upload' },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`rounded-lg px-4 py-2 text-xs font-semibold transition ${
              tab === t.key
                ? 'bg-orange-500 text-white shadow-orangeGlow'
                : 'border border-slate-700 bg-charcoal-800 text-slate-300 hover:border-orange-500/40'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Depth Selector */}
      <GlassCard>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-orange-400">
              LangGraph Investigation Depth
            </div>
            <div className="text-xs text-slate-400">
              Choose Level 1 (Root Cause) or Level 1 + Level 2 (Remediation Advisory &amp; Approval Package).
            </div>
          </div>
          <select
            value={level}
            onChange={(e) => setLevel(e.target.value)}
            className="rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs font-medium text-white"
          >
            <option value="LEVEL_02">LEVEL 1 + LEVEL 2 (Full Investigation &amp; Approval Package)</option>
            <option value="LEVEL_01">LEVEL 1 ONLY (Detection &amp; Root Cause Diagnosis)</option>
          </select>
        </div>
      </GlassCard>

      {tab === 'scenario' && (
        <GlassCard>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
              Select Incident Scenario Fixture [SIMULATED]
            </h2>
            <button
              disabled={submitting}
              onClick={handleRunScenario}
              className="inline-flex items-center gap-2 rounded-lg bg-orange-500 px-4 py-2 text-xs font-bold text-white hover:bg-orange-400 disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5" />
              {submitting ? 'Investigating...' : 'Run Selected Scenario'}
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {allScenarios.map((sc) => {
              const active = selectedScenario === sc.scenario_key;
              return (
                <button
                  key={sc.scenario_key}
                  onClick={() => setSelectedScenario(sc.scenario_key)}
                  className={`rounded-xl border p-3.5 text-left text-xs transition ${
                    active
                      ? 'border-orange-500 bg-orange-500/15 shadow-orangeGlow'
                      : 'border-slate-700/70 bg-charcoal-800/75 hover:border-orange-500/40'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-bold text-orange-300">
                      {sc.category === 'primary_demo'
                        ? 'PRIMARY DEMO'
                        : sc.is_unseen_eval
                        ? 'UNSEEN EVAL'
                        : sc.failure_domain.toUpperCase()}
                    </span>
                    <SeverityBadge severity={sc.severity} />
                  </div>
                  <div className="mt-1.5 font-semibold text-white">{sc.title}</div>
                  <div className="mt-1 font-mono text-[11px] text-slate-400">
                    {sc.primary_service} · {sc.metric_name}
                  </div>
                </button>
              );
            })}
          </div>
        </GlassCard>
      )}

      {tab === 'manual' && (
        <GlassCard>
          <form onSubmit={handleManualSubmit} className="space-y-4">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">
              Manual Abnormal Signal Entry
            </h2>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div>
                <label className="block text-xs font-medium text-slate-300">Incident Title</label>
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Pipeline Schema Failure on customer-etl-pipeline"
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">Signal Source</label>
                <select
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                >
                  <option value="Manual Signal Entry">Manual Signal Entry</option>
                  <option value="Prometheus Alertmanager">Prometheus Alertmanager</option>
                  <option value="OpenSearch Log Monitor">OpenSearch Log Monitor</option>
                  <option value="OpenTelemetry Collector">OpenTelemetry Collector</option>
                  <option value="Data Pipeline Orchestrator">Data Pipeline Orchestrator</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">Affected Service / Pipeline *</label>
                <input
                  required
                  value={serviceName}
                  onChange={(e) => setServiceName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">Metric Name *</label>
                <input
                  required
                  value={metricName}
                  onChange={(e) => setMetricName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">Observed Value *</label>
                <input
                  required
                  type="number"
                  step="any"
                  value={observedValue}
                  onChange={(e) => setObservedValue(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">Baseline Mean</label>
                <input
                  type="number"
                  step="any"
                  value={baselineMean}
                  onChange={(e) => setBaselineMean(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-300">Signal Timestamp (ISO-8601)</label>
                <input
                  value={timestamp}
                  onChange={(e) => setTimestamp(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 font-mono text-xs text-white"
                />
              </div>
              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-300">Incident Description / Raw Log Event</label>
                <textarea
                  rows={4}
                  value={rawMessage}
                  onChange={(e) => setRawMessage(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-600 bg-charcoal-900 px-3 py-2 text-xs text-white"
                />
              </div>
            </div>
            <div className="flex justify-end">
              <button
                disabled={submitting}
                type="submit"
                className="inline-flex items-center gap-2 rounded-lg bg-orange-500 px-4 py-2 text-xs font-bold text-white hover:bg-orange-400 disabled:opacity-60"
              >
                <Send className="h-3.5 w-3.5" />
                {submitting ? 'Ingesting & Investigating...' : 'Submit Signal & Run Investigation'}
              </button>
            </div>
          </form>
        </GlassCard>
      )}

      {tab === 'json' && (
        <GlassCard className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-orange-400">
              <FileJson className="h-4 w-4" />
              JSON Signal Upload (Max 1 MB · Sanitized)
            </h2>
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-600 bg-charcoal-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-orange-500/50">
              <Upload className="h-3.5 w-3.5 text-orange-400" />
              Upload .json File
              <input type="file" accept=".json,application/json" onChange={handleFileUpload} className="hidden" />
            </label>
          </div>
          <textarea
            rows={12}
            value={jsonText}
            onChange={(e) => setJsonText(e.target.value)}
            className="w-full rounded-xl border border-slate-600 bg-charcoal-950 p-4 font-mono text-xs text-slate-200 focus:border-orange-500 focus:outline-none"
          />
          <div className="flex justify-end">
            <button
              disabled={submitting}
              onClick={handleJsonSubmit}
              className="inline-flex items-center gap-2 rounded-lg bg-orange-500 px-4 py-2 text-xs font-bold text-white hover:bg-orange-400 disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5" />
              {submitting ? 'Validating & Investigating...' : 'Validate JSON & Investigate'}
            </button>
          </div>
        </GlassCard>
      )}
    </div>
  );
}

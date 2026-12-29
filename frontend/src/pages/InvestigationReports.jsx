import React, { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { api } from '../services/api';
import { GlassCard, PageHeader, StatusPill } from '../components/SharedUI';

export default function InvestigationReports() {
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.getReports().then((r) => {
      const list = r.reports || [];
      setReports(list);
      if (list.length > 0) setSelected(list[0]);
    });
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Investigation & Approval Reports"
        subtitle="Exportable Level 1 diagnosis reports and Level 2 JSON, Markdown, and PDF approval packages"
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlassCard className="space-y-2.5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-orange-400">Generated Reports</h2>
          {reports.map((rep) => (
            <button
              key={rep.report_id}
              onClick={() => setSelected(rep)}
              className={`block w-full rounded-lg border p-3 text-left text-xs transition ${
                selected?.report_id === rep.report_id
                  ? 'border-orange-500 bg-orange-500/15'
                  : 'border-slate-700/70 bg-charcoal-800/80 hover:border-orange-500/45'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-orange-300">{rep.incident_id}</span>
                <StatusPill status={rep.status} />
              </div>
              <p className="mt-1 line-clamp-2 text-slate-200">{rep.probable_root_cause}</p>
            </button>
          ))}
        </GlassCard>

        <GlassCard className="lg:col-span-2">
          {selected ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-white">
                    {selected.incident_id} — {selected.report_id}
                  </h2>
                  <p className="text-xs text-slate-400">Investigation: {selected.investigation_id}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {selected.approval_package_id && (
                    <>
                      <a
                        href={api.getExportUrl(selected.incident_id, 'json')}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-charcoal-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-orange-500/50"
                      >
                        <Download className="h-3.5 w-3.5 text-orange-400" />
                        JSON
                      </a>
                      <a
                        href={api.getExportUrl(selected.incident_id, 'md')}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-charcoal-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-orange-500/50"
                      >
                        <Download className="h-3.5 w-3.5 text-orange-400" />
                        Markdown
                      </a>
                      <a
                        href={api.getExportUrl(selected.incident_id, 'pdf')}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-orange-500 px-3 py-1.5 text-xs font-bold text-white hover:bg-orange-400"
                      >
                        <Download className="h-3.5 w-3.5" />
                        Download PDF
                      </a>
                    </>
                  )}
                </div>
              </div>

              <pre className="max-h-[480px] overflow-auto rounded-xl border border-slate-800 bg-navy-950 p-4 font-mono text-xs leading-relaxed text-slate-200 whitespace-pre-wrap">
                {selected.approval_markdown || selected.diagnosis_markdown}
              </pre>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Select a report to preview and download.</p>
          )}
        </GlassCard>
      </div>
    </div>
  );
}

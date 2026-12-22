import React from 'react';
import { useSeyonex } from '../context/SeyonexContext';
import { EmptyState, PageHeader, SimulatedBadge } from '../components/SharedUI';
import EvidenceDnaFlow from '../visualizations/EvidenceDnaFlow';

export default function EvidenceDnaGraph() {
  const { incidentDetail } = useSeyonex();

  if (!incidentDetail) {
    return <EmptyState title="No Incident Selected" description="Select an incident to render its Evidence DNA Graph." />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Evidence DNA Graph"
        subtitle="Interactive React Flow provenance graph linking Incident → Anomalies → Retrieved Evidence → Hypotheses → Service Origin"
        actions={<SimulatedBadge isSimulated={incidentDetail.incident?.is_simulated} />}
      />

      <EvidenceDnaFlow
        incident={incidentDetail.incident}
        evidence={incidentDetail.evidence || []}
        hypotheses={incidentDetail.hypotheses || []}
        dependencyGraph={incidentDetail.latest_investigation?.dependency_graph || {}}
      />
    </div>
  );
}

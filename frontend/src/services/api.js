import axios from 'axios';

const client = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

export const api = {
  getOverview: () => client.get('/dashboard/overview').then((r) => r.data),
  getLiveMonitoring: (serviceName) =>
    client.get('/monitoring/live', { params: serviceName ? { service_name: serviceName } : {} }).then((r) => r.data),
  getAnomalies: () => client.get('/anomalies').then((r) => r.data),
  getIncidents: () => client.get('/incidents').then((r) => r.data),
  getIncidentDetail: (incidentId) => client.get(`/incidents/${incidentId}`).then((r) => r.data),
  investigateSignal: (payload) => client.post('/incidents/investigate', payload).then((r) => r.data),
  getInvestigations: () => client.get('/investigations').then((r) => r.data),
  getInvestigationDetail: (invId) => client.get(`/investigations/${invId}`).then((r) => r.data),
  getEvidence: (incidentId) => client.get(`/evidence/${incidentId}`).then((r) => r.data),
  getRootCause: (incidentId) => client.get(`/root-cause/${incidentId}`).then((r) => r.data),
  getDependencies: (incidentId) =>
    client.get('/dependencies', { params: incidentId ? { incident_id: incidentId } : {} }).then((r) => r.data),
  getAgentsStatus: () => client.get('/agents/status').then((r) => r.data),
  getReports: () => client.get('/reports').then((r) => r.data),
  getSecurityAudit: () => client.get('/security/audit').then((r) => r.data),
  getReadOnlyStatus: () => client.get('/security/readonly-status').then((r) => r.data),
  getApprovals: () => client.get('/approvals').then((r) => r.data),
  recordApprovalDecision: (packageId, payload) =>
    client.post(`/approval/${packageId}/decision`, payload).then((r) => r.data),
  getScenarios: () => client.get('/scenarios').then((r) => r.data),
  getDataSources: () => client.get('/data-sources').then((r) => r.data),
  getTools: () => client.get('/tools').then((r) => r.data),
  getEvaluationRuns: () => client.get('/evaluation/runs').then((r) => r.data),
};

export function createLiveSocket(onMessage, onStatus) {
  const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
  const wsUrl = `${protocol}://${window.location.host}/ws/live`;
  const ws = new WebSocket(wsUrl);
  ws.onopen = () => onStatus && onStatus('CONNECTED');
  ws.onclose = () => onStatus && onStatus('DISCONNECTED');
  ws.onerror = () => onStatus && onStatus('ERROR');
  ws.onmessage = (evt) => {
    try {
      const data = JSON.parse(evt.data);
      onMessage && onMessage(data);
    } catch {
      // ignore malformed frames
    }
  };
  return ws;
}

import axios from 'axios';

const API_ORIGIN = (import.meta.env.VITE_API_BASE_URL || '')
  .trim()
  .replace(/\/+$/, '')
  .replace(/\/api\/v1$/, '');
const API_BASE_URL = API_ORIGIN ? `${API_ORIGIN}/api/v1` : '/api/v1';

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000,
});

export const api = {
  getHealth: () => client.get('/health').then((r) => r.data),
  getSettings: () => client.get('/settings').then((r) => r.data),
  getOverview: () => client.get('/dashboard/overview').then((r) => r.data),
  getLiveMonitoring: (serviceName) =>
    client.get('/monitoring/live', { params: serviceName ? { service_name: serviceName } : {} }).then((r) => r.data),
  getAnomalies: () => client.get('/anomalies').then((r) => r.data),
  ingestSignal: (payload) => client.post('/signals', payload).then((r) => r.data),
  createIncident: (payload) => client.post('/incidents', payload).then((r) => r.data),
  getIncidents: () => client.get('/incidents').then((r) => r.data),
  getIncidentDetail: (incidentId) => client.get(`/incidents/${incidentId}`).then((r) => r.data),
  investigateSignal: (payload) => client.post('/incidents/investigate', payload).then((r) => r.data),
  investigateIncident: (incidentId, payload) =>
    client.post(`/incidents/${incidentId}/investigate`, payload || {}).then((r) => r.data),
  getInvestigations: () => client.get('/investigations').then((r) => r.data),
  getInvestigationDetail: (invId) => client.get(`/investigations/${invId}`).then((r) => r.data),
  getEvidence: (incidentId) => client.get(`/incidents/${incidentId}/evidence`).then((r) => r.data),
  getTimeline: (incidentId) => client.get(`/incidents/${incidentId}/timeline`).then((r) => r.data),
  getHypotheses: (incidentId) => client.get(`/incidents/${incidentId}/hypotheses`).then((r) => r.data),
  getRootCause: (incidentId) => client.get(`/incidents/${incidentId}/diagnosis`).then((r) => r.data),
  getRecommendations: (incidentId) => client.get(`/incidents/${incidentId}/recommendations`).then((r) => r.data),
  getDependencies: (incidentId) =>
    client.get(incidentId ? `/incidents/${incidentId}/dependencies` : '/incidents/none/dependencies').then((r) => r.data),
  getAgentsStatus: () => client.get('/agents/status').then((r) => r.data),
  getReports: () => client.get('/reports').then((r) => r.data),
  getSecurityAudit: () => client.get('/audit').then((r) => r.data),
  getIncidentAudit: (incidentId) => client.get(`/audit/${incidentId}`).then((r) => r.data),
  getReadOnlyStatus: () => client.get('/security/readonly-status').then((r) => r.data),
  getApprovals: () => client.get('/approval-packages').then((r) => r.data),
  recordApprovalDecision: (packageId, payload) =>
    client.post(`/approval-packages/${packageId}/decision`, payload).then((r) => r.data),
  getExportUrl: (incidentId, format) =>
    `${API_BASE_URL}/incidents/${encodeURIComponent(incidentId)}/approval-package/export?format=${encodeURIComponent(format)}`,
  getScenarios: () => client.get('/scenarios').then((r) => r.data),
  runScenario: (scenarioId, payload) =>
    client.post(`/scenarios/${scenarioId}/run`, payload || {}).then((r) => r.data),
  getDataSources: () => client.get('/data-sources').then((r) => r.data),
  getTools: () => client.get('/tools').then((r) => r.data),
  getEvaluationRuns: () => client.get('/evaluation/runs').then((r) => r.data),
};

export function createLiveSocket(onMessage, onStatus) {
  let wsUrl;
  if (API_ORIGIN && /^https?:\/\//i.test(API_ORIGIN)) {
    wsUrl = `${API_ORIGIN.replace(/^http/i, 'ws')}/ws/live`;
  } else {
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    wsUrl = `${protocol}://${window.location.host}/ws/live`;
  }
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

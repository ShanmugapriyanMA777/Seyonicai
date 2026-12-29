import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { SeyonexProvider } from './context/SeyonexContext';
import AgentActivityCenter from './pages/AgentActivityCenter';
import ApprovalManagement from './pages/ApprovalManagement';
import DataSourceIntegration from './pages/DataSourceIntegration';
import EvidenceDnaGraph from './pages/EvidenceDnaGraph';
import ExecutiveDashboard from './pages/ExecutiveDashboard';
import FailurePropagationMap from './pages/FailurePropagationMap';
import HypothesisTournament from './pages/HypothesisTournament';
import IncidentDetectionCenter from './pages/IncidentDetectionCenter';
import IncidentIntake from './pages/IncidentIntake';
import IncidentTimeMachine from './pages/IncidentTimeMachine';
import InvestigationReports from './pages/InvestigationReports';
import InvestigationWorkspace from './pages/InvestigationWorkspace';
import LiveMonitoring from './pages/LiveMonitoring';
import RemediationAdvisory from './pages/RemediationAdvisory';
import RootCauseAnalysis from './pages/RootCauseAnalysis';
import SecurityAuditCenter from './pages/SecurityAuditCenter';
import SystemSettings from './pages/SystemSettings';

export default function App() {
  return (
    <BrowserRouter>
      <SeyonexProvider>
        <Layout>
          <Routes>
            <Route path="/" element={<ExecutiveDashboard />} />
            <Route path="/intake" element={<IncidentIntake />} />
            <Route path="/investigations" element={<InvestigationWorkspace />} />
            <Route path="/time-machine" element={<IncidentTimeMachine />} />
            <Route path="/evidence-dna" element={<EvidenceDnaGraph />} />
            <Route path="/hypothesis-tournament" element={<HypothesisTournament />} />
            <Route path="/propagation-map" element={<FailurePropagationMap />} />
            <Route path="/root-cause" element={<RootCauseAnalysis />} />
            <Route path="/remediation" element={<RemediationAdvisory />} />
            <Route path="/approvals" element={<ApprovalManagement />} />
            <Route path="/audit" element={<SecurityAuditCenter />} />
            <Route path="/security" element={<SecurityAuditCenter />} />
            <Route path="/settings" element={<SystemSettings />} />
            <Route path="/data-sources" element={<DataSourceIntegration />} />
            <Route path="/monitoring" element={<LiveMonitoring />} />
            <Route path="/anomalies" element={<IncidentDetectionCenter />} />
            <Route path="/agents" element={<AgentActivityCenter />} />
            <Route path="/reports" element={<InvestigationReports />} />
          </Routes>
        </Layout>
      </SeyonexProvider>
    </BrowserRouter>
  );
}

import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, createLiveSocket } from '../services/api';

const SeyonexContext = createContext(null);

export function SeyonexProvider({ children }) {
  const [overview, setOverview] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState(null);
  const [incidentDetail, setIncidentDetail] = useState(null);
  const [scenarios, setScenarios] = useState({ standard_scenarios: [], unseen_scenarios: [] });
  const [wsStatus, setWsStatus] = useState('CONNECTING');
  const [liveEvents, setLiveEvents] = useState([]);
  const [investigating, setInvestigating] = useState(false);
  const [loading, setLoading] = useState(true);

  const refreshCore = useCallback(async () => {
    try {
      const [ov, incRes, scenRes] = await Promise.all([
        api.getOverview(),
        api.getIncidents(),
        api.getScenarios(),
      ]);
      setOverview(ov);
      const list = incRes.incidents || [];
      setIncidents(list);
      setScenarios(scenRes);
      setSelectedIncidentId((prev) => {
        if (prev && list.some((i) => i.incident_id === prev)) return prev;
        return list[0]?.incident_id || null;
      });
    } catch (err) {
      console.error('Failed to refresh SEYONEX state', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadIncidentDetail = useCallback(async (incId) => {
    if (!incId) {
      setIncidentDetail(null);
      return;
    }
    try {
      const detail = await api.getIncidentDetail(incId);
      setIncidentDetail(detail);
    } catch (err) {
      console.error('Failed to load incident detail', err);
    }
  }, []);

  useEffect(() => {
    refreshCore();
  }, [refreshCore]);

  useEffect(() => {
    if (selectedIncidentId) {
      loadIncidentDetail(selectedIncidentId);
    }
  }, [selectedIncidentId, loadIncidentDetail]);

  useEffect(() => {
    const ws = createLiveSocket(
      (msg) => {
        setLiveEvents((prev) => [{ ...msg, receivedAt: new Date().toISOString() }, ...prev].slice(0, 30));
        if (msg.type === 'investigation_completed' || msg.type === 'approval_decision_recorded') {
          refreshCore();
          if (msg.incident_id) {
            setSelectedIncidentId(msg.incident_id);
            loadIncidentDetail(msg.incident_id);
          }
        }
      },
      setWsStatus
    );
    return () => ws.close();
  }, [refreshCore, loadIncidentDetail]);

  const runInvestigation = useCallback(
    async (payload) => {
      setInvestigating(true);
      try {
        const res = await api.investigateSignal(payload);
        await refreshCore();
        setSelectedIncidentId(res.incident_id);
        await loadIncidentDetail(res.incident_id);
        return res;
      } finally {
        setInvestigating(false);
      }
    },
    [refreshCore, loadIncidentDetail]
  );

  return (
    <SeyonexContext.Provider
      value={{
        overview,
        incidents,
        selectedIncidentId,
        setSelectedIncidentId,
        incidentDetail,
        scenarios,
        wsStatus,
        liveEvents,
        investigating,
        loading,
        refreshCore,
        loadIncidentDetail,
        runInvestigation,
      }}
    >
      {children}
    </SeyonexContext.Provider>
  );
}

export function useSeyonex() {
  const ctx = useContext(SeyonexContext);
  if (!ctx) throw new Error('useSeyonex must be used inside SeyonexProvider');
  return ctx;
}

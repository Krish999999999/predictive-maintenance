/**
 * MachineGuard — API Service
 * REST API client for communicating with the FastAPI backend.
 */

const API_BASE = 'http://localhost:8000';

async function fetchJSON(url, options = {}) {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  // Status
  getStatus: () => fetchJSON('/api/status'),
  getHealth: () => fetchJSON('/api/health'),

  // Readings
  getRecentReadings: (machineId = 'Motor-01', limit = 50) =>
    fetchJSON(`/api/readings/recent?machine_id=${machineId}&limit=${limit}`),

  getReadings: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.machine_id) qs.set('machine_id', params.machine_id);
    if (params.start_date) qs.set('start_date', params.start_date);
    if (params.end_date) qs.set('end_date', params.end_date);
    if (params.page) qs.set('page', params.page);
    if (params.page_size) qs.set('page_size', params.page_size);
    return fetchJSON(`/api/readings?${qs.toString()}`);
  },

  exportCSV: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.machine_id) qs.set('machine_id', params.machine_id);
    if (params.start_date) qs.set('start_date', params.start_date);
    if (params.end_date) qs.set('end_date', params.end_date);
    return `${API_BASE}/api/readings/export?${qs.toString()}`;
  },

  // AI Analysis
  triggerAnalysis: (machineId = 'Motor-01') =>
    fetchJSON(`/api/ai/analyze?machine_id=${machineId}`, { method: 'POST' }),

  getLatestAnalysis: (machineId = 'Motor-01') =>
    fetchJSON(`/api/ai/latest?machine_id=${machineId}`),

  getAnalysisHistory: (machineId = 'Motor-01', limit = 20) =>
    fetchJSON(`/api/ai/history?machine_id=${machineId}&limit=${limit}`),

  // Alerts
  getAlerts: (machineId = 'Motor-01', limit = 20) =>
    fetchJSON(`/api/alerts?machine_id=${machineId}&limit=${limit}`),

  // Machines
  getMachines: () => fetchJSON('/api/machines'),
  updateMachine: (data) =>
    fetchJSON('/api/machines', { method: 'POST', body: JSON.stringify(data) }),

  // Serial
  getSerialPorts: () => fetchJSON('/api/serial/ports'),
  connectSerial: (data) =>
    fetchJSON('/api/serial/connect', { method: 'POST', body: JSON.stringify(data) }),
  disconnectSerial: () =>
    fetchJSON('/api/serial/disconnect', { method: 'POST' }),

  // Demo
  startDemo: () => fetchJSON('/api/demo/start', { method: 'POST' }),
  stopDemo: () => fetchJSON('/api/demo/stop', { method: 'POST' }),
};

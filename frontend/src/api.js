import axios from 'axios'

const BASE = '/api'

export const api = {
  health: () => axios.get(`${BASE}/health`),
  getScenarios: () => axios.get(`${BASE}/scenarios`),
  getConfig: () => axios.get(`${BASE}/config`),
  loadProblem: (sessionId, scenario, horizonDays) =>
    axios.post(`${BASE}/problem`, { session_id: sessionId, scenario, horizon_days: horizonDays }),
  solve: (sessionId, timeLimit) =>
    axios.post(`${BASE}/solve`, { session_id: sessionId, time_limit: timeLimit }),
  getSchedule: (sessionId) =>
    axios.get(`${BASE}/schedule`, { params: { session_id: sessionId } }),
  repair: (sessionId, params) =>
    axios.post(`${BASE}/repair`, { session_id: sessionId, ...params }),
  benchmark: (horizonDays, timeLimit) =>
    axios.post(`${BASE}/benchmark`, { horizon_days: horizonDays, time_limit: timeLimit }),
  getNurses: (sessionId) =>
    axios.get(`${BASE}/nurses`, { params: { session_id: sessionId } }),
}

export const SHIFT_LABELS = { '-1': 'Off', '0': 'M', '1': 'E', '2': 'N' }
export const SHIFT_FULL = { '-1': 'Off', '0': 'Morning', '1': 'Evening', '2': 'Night' }
export const SHIFT_COLORS = {
  '-1': { bg: 'badge-off', cell: '#1e2d4a', text: '#4a5d80' },
  '0':  { bg: 'badge-morning', cell: 'rgba(246,200,95,0.18)', text: '#F6C85F' },
  '1':  { bg: 'badge-evening', cell: 'rgba(111,159,216,0.18)', text: '#6F9FD8' },
  '2':  { bg: 'badge-night', cell: 'rgba(91,75,138,0.3)', text: '#a78bfa' },
}

export const SESSION_ID = 'roster_session_' + Math.random().toString(36).slice(2, 10)

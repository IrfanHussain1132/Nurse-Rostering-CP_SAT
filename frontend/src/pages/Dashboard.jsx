import { useEffect, useState } from 'react'
import { useApp } from '../context/AppContext'
import { api } from '../api'
import {
  StatCard, SectionHeader, Label, WeightRow, Alert, Loader
} from '../components/UI'
import {
  Users, CalendarDays, Activity, Cpu, RefreshCw,
  TrendingUp, Shield, Clock, ChevronRight, Database
} from 'lucide-react'

export default function Dashboard() {
  const {
    scenario, setScenario,
    horizonDays, setHorizonDays,
    problem, schedule, metrics,
    loadProblem, loading, errors, config, loadConfig,
  } = useApp()

  const [scenarios, setScenarios] = useState([])

  useEffect(() => {
    loadConfig()
    api.getScenarios().then(r => setScenarios(r.data.scenarios)).catch(() => {})
    if (!problem) loadProblem()
  }, [])

  const handleLoad = () => loadProblem(scenario, horizonDays)

  return (
    <div className="slide-in">
      <SectionHeader
        title="🏥 Nurse Rostering Dashboard"
        subtitle="CP-SAT-powered intelligent scheduling with multi-objective fairness optimization"
      />

      {errors.problem && <Alert type="error">{errors.problem}</Alert>}

      {/* Top KPI cards */}
      {problem && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 14, marginBottom: 24 }}>
          <StatCard label="Active Nurses" value={problem.num_nurses} icon={Users} color="var(--accent-blue)" />
          <StatCard label="Planning Days" value={problem.num_days} icon={CalendarDays} color="var(--accent-indigo)" />
          <StatCard label="ICU-Skilled" value={problem.icu_skilled_count} icon={Shield} color="var(--accent-purple)" />
          <StatCard label="Scenario" value={problem.scenario_name} icon={Activity} color="var(--accent-emerald)"
            sub={problem.num_days + '-day horizon'} />
        </div>
      )}

      {/* Two-column layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 20 }}>

        {/* Settings card */}
        <div className="glass-card" style={{ padding: 24 }}>
          <h3 style={{ fontWeight: 700, marginBottom: 18, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Cpu size={16} style={{ color: 'var(--accent-blue)' }} />
            Solver Configuration
          </h3>

          <div style={{ marginBottom: 16 }}>
            <Label>Demand Scenario</Label>
            <select
              className="select-input"
              value={scenario}
              onChange={e => setScenario(e.target.value)}
            >
              {scenarios.map(s => (
                <option key={s.name} value={s.name}>{s.name} — {s.label}</option>
              ))}
            </select>
            {scenarios.find(s => s.name === scenario) && (
              <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: 4 }}>
                {scenarios.find(s => s.name === scenario)?.description}
              </p>
            )}
          </div>

          <div style={{ marginBottom: 16 }}>
            <Label>Planning Horizon: {horizonDays} Days</Label>
            <input
              type="range"
              className="range-input"
              min={7} max={28} step={7}
              value={horizonDays}
              onChange={e => setHorizonDays(Number(e.target.value))}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 3 }}>
              <span>7d</span><span>14d</span><span>21d</span><span>28d</span>
            </div>
          </div>

          <button className="btn-primary" onClick={handleLoad} disabled={loading.problem}
            style={{ width: '100%', justifyContent: 'center' }}>
            {loading.problem ? <><div className="spinner" /> Loading…</> : <><RefreshCw size={14} /> Load Problem</>}
          </button>
        </div>

        {/* Weights card */}
        {config && (
          <div className="glass-card" style={{ padding: 24 }}>
            <h3 style={{ fontWeight: 700, marginBottom: 18, display: 'flex', alignItems: 'center', gap: 8 }}>
              <TrendingUp size={16} style={{ color: 'var(--accent-purple)' }} />
              Multi-Objective Weights
            </h3>
            <WeightRow label="Workload Balance" value={config.weights.workload} color="var(--accent-blue)" />
            <WeightRow label="Night Equity" value={config.weights.night} color="var(--accent-indigo)" />
            <WeightRow label="Weekend Equity" value={config.weights.weekend} color="var(--accent-purple)" />
            <WeightRow label="Preferences" value={config.weights.preference} color="var(--accent-cyan)" />
            <WeightRow label="Overstaffing Penalty" value={config.weights.overstaff} color="var(--accent-emerald)" />
            <WeightRow label="Disruption Cost" value={config.weights.disruption} color="var(--accent-rose)" />
          </div>
        )}
      </div>

      {/* Demand table */}
      {problem && (
        <div className="glass-card" style={{ padding: 24 }}>
          <h3 style={{ fontWeight: 700, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Database size={16} style={{ color: 'var(--accent-cyan)' }} />
            Staffing Requirements (Demand Matrix)
          </h3>
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Day</th>
                  <th>Type</th>
                  <th style={{ color: '#F6C85F' }}>Morning</th>
                  <th style={{ color: '#6F9FD8' }}>Evening</th>
                  <th style={{ color: '#a78bfa' }}>Night</th>
                  <th>Total</th>
                </tr>
              </thead>
              <tbody>
                {problem.demand.map((row) => (
                  <tr key={row.day}>
                    <td style={{ fontWeight: 600, fontFamily: "'JetBrains Mono', monospace" }}>
                      Day {row.day}
                    </td>
                    <td>
                      <span style={{
                        fontSize: '0.72rem', fontWeight: 600,
                        color: row.is_weekend ? '#a78bfa' : 'var(--text-muted)',
                        background: row.is_weekend ? 'rgba(139,92,246,0.12)' : 'rgba(74,93,128,0.15)',
                        padding: '2px 8px', borderRadius: 999,
                      }}>
                        {row.is_weekend ? 'Weekend' : 'Weekday'}
                      </span>
                    </td>
                    <td style={{ color: '#F6C85F', fontWeight: 700 }}>{row.morning}</td>
                    <td style={{ color: '#6F9FD8', fontWeight: 700 }}>{row.evening}</td>
                    <td style={{ color: '#a78bfa', fontWeight: 700 }}>{row.night}</td>
                    <td style={{ fontWeight: 700 }}>{row.total}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Nurse registry */}
      {problem && (
        <div className="glass-card" style={{ padding: 24, marginTop: 16 }}>
          <h3 style={{ fontWeight: 700, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
            <Users size={16} style={{ color: 'var(--accent-emerald)' }} />
            Nurse Registry & Qualifications
          </h3>
          <div style={{ overflowX: 'auto', maxHeight: 360 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Skills</th>
                  <th>ICU</th>
                  <th>Max Weekly</th>
                  <th>Max Consec.</th>
                  <th>Leave Days</th>
                </tr>
              </thead>
              <tbody>
                {problem.nurses.map(n => (
                  <tr key={n.nurse_id}>
                    <td style={{ fontFamily: "'JetBrains Mono', monospace", fontWeight: 600, color: 'var(--accent-blue)' }}>
                      {n.nurse_id}
                    </td>
                    <td style={{ fontWeight: 500 }}>{n.name}</td>
                    <td>
                      {n.skills.map(s => (
                        <span key={s} style={{
                          display: 'inline-block', marginRight: 4, marginBottom: 2,
                          fontSize: '0.68rem', fontWeight: 600,
                          background: s === 'icu' ? 'rgba(139,92,246,0.15)' : 'rgba(59,130,246,0.1)',
                          color: s === 'icu' ? '#a78bfa' : '#93c5fd',
                          padding: '2px 6px', borderRadius: 999,
                        }}>{s}</span>
                      ))}
                    </td>
                    <td>
                      {n.is_skilled
                        ? <span style={{ color: '#a78bfa', fontWeight: 700 }}>✓</span>
                        : <span style={{ color: 'var(--text-muted)' }}>—</span>}
                    </td>
                    <td style={{ textAlign: 'center' }}>{n.max_weekly_shifts}</td>
                    <td style={{ textAlign: 'center' }}>{n.max_consecutive_days}</td>
                    <td style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                      {n.leave_days.length ? n.leave_days.join(', ') : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {!problem && !loading.problem && (
        <div className="glass-card" style={{ padding: 40, textAlign: 'center' }}>
          <div style={{ fontSize: '3rem', marginBottom: 12 }}>🏥</div>
          <div style={{ fontWeight: 700, fontSize: '1.1rem', marginBottom: 8 }}>Load a Problem to Begin</div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.875rem', marginBottom: 20 }}>
            Select a demand scenario and planning horizon, then click "Load Problem"
          </div>
          <button className="btn-primary" onClick={handleLoad} style={{ margin: 'auto' }}>
            <RefreshCw size={14} /> Load Problem
          </button>
        </div>
      )}
    </div>
  )
}

import { useApp } from '../context/AppContext'
import { SectionHeader, Alert } from '../components/UI'
import { TrendingUp, PlayCircle } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, Legend, RadarChart,
  PolarGrid, PolarAngleAxis, Radar,
} from 'recharts'

const GRID_COLOR = '#1e2d4a'
const TEXT_COLOR = '#8899bb'

const SCENARIO_COLORS = {
  Low: '#10b981',
  Normal: '#3b82f6',
  High: '#f43f5e',
}

const METRICS_LABELS = [
  { key: 'coverage_pct', label: 'Coverage %', fmt: v => `${v.toFixed(1)}%`, color: '#10b981' },
  { key: 'jain_fairness_index', label: "Jain's Fairness", fmt: v => v.toFixed(4), color: '#6366f1' },
  { key: 'std_total_shifts', label: 'Workload Std Dev', fmt: v => v.toFixed(3), color: '#3b82f6' },
  { key: 'std_night_shifts', label: 'Night Std Dev', fmt: v => v.toFixed(3), color: '#8b5cf6' },
  { key: 'solver_time', label: 'Solve Time (s)', fmt: v => `${v.toFixed(2)}s`, color: '#f59e0b' },
  { key: 'objective_value', label: 'Objective Score', fmt: v => v.toFixed(1), color: '#f43f5e' },
]

export default function Benchmark() {
  const { horizonDays, benchmarkResults, runBenchmark, loading, errors } = useApp()

  const hasResults = benchmarkResults && Object.keys(benchmarkResults).length > 0
  const scenarios = hasResults ? Object.keys(benchmarkResults) : []

  // Bar chart data: one bar group per metric
  const barData = METRICS_LABELS.map(({ key, label }) => {
    const row = { metric: label }
    scenarios.forEach(sc => {
      row[sc] = benchmarkResults[sc]?.[key] || 0
    })
    return row
  })

  // Summary table rows
  const tableRows = scenarios.map(sc => {
    const d = benchmarkResults[sc]
    return {
      scenario: sc,
      coverage: d.coverage_pct,
      total_demand: d.total_demand,
      covered_demand: d.covered_demand,
      jain: d.jain_fairness_index,
      workload_std: d.std_total_shifts,
      night_std: d.std_night_shifts,
      solve_time: d.solver_time,
      objective: d.objective_value,
      status: d.status,
    }
  })

  // Radar data
  const radarData = [
    { metric: 'Coverage', ...Object.fromEntries(scenarios.map(sc => [sc, benchmarkResults[sc]?.coverage_pct || 0])) },
    { metric: 'Fairness×100', ...Object.fromEntries(scenarios.map(sc => [sc, (benchmarkResults[sc]?.jain_fairness_index || 0) * 100])) },
    { metric: 'Overstaffing', ...Object.fromEntries(scenarios.map(sc => [sc, benchmarkResults[sc]?.overstaff || 0])) },
  ]

  return (
    <div className="slide-in">
      <SectionHeader
        title="📈 Scenario Comparison"
        subtitle="Evaluate schedule performance, fairness, and computational effort across Low / Normal / High demand scenarios."
      />

      {/* Run button */}
      <div className="glass-card" style={{ padding: 24, marginBottom: 20 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <div style={{ fontWeight: 700, fontSize: '1rem', marginBottom: 4 }}>Multi-Scenario Benchmark</div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              Solves CP-SAT for Low, Normal, and High demand — comparing metrics across all three.
              Horizon: {horizonDays} days · Time limit: 15s per scenario
            </div>
          </div>
          <button
            className="btn-primary"
            onClick={runBenchmark}
            disabled={loading.benchmark}
            style={{ padding: '12px 24px' }}
          >
            {loading.benchmark
              ? <><div className="spinner" /> Running Benchmark…</>
              : <><PlayCircle size={16} /> Run Multi-Scenario Benchmark</>
            }
          </button>
        </div>

        {loading.benchmark && (
          <div style={{ marginTop: 14 }}>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: 6 }}>
              Solving Low → Normal → High scenarios sequentially…
            </div>
            <div style={{ background: 'var(--border)', borderRadius: 999, height: 4, overflow: 'hidden' }}>
              <div className="progress-bar" style={{ width: '100%' }} />
            </div>
          </div>
        )}
      </div>

      {errors.benchmark && <Alert type="error">{errors.benchmark}</Alert>}

      {hasResults && (
        <>
          {/* Scenario badges */}
          <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
            {scenarios.map(sc => (
              <div key={sc} style={{
                flex: 1, minWidth: 180, padding: '14px 20px',
                borderRadius: 12, border: `1px solid ${SCENARIO_COLORS[sc]}40`,
                background: `${SCENARIO_COLORS[sc]}12`,
              }}>
                <div style={{ fontSize: '0.7rem', fontWeight: 700, color: SCENARIO_COLORS[sc],
                  textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 6 }}>
                  {sc} Demand
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                  <Kv label="Status" value={benchmarkResults[sc].status} color={SCENARIO_COLORS[sc]} />
                  <Kv label="Coverage" value={`${benchmarkResults[sc].coverage_pct?.toFixed(1)}%`} />
                  <Kv label="Jain" value={benchmarkResults[sc].jain_fairness_index?.toFixed(4)} />
                  <Kv label="Solve Time" value={`${benchmarkResults[sc].solver_time?.toFixed(2)}s`} />
                </div>
              </div>
            ))}
          </div>

          {/* Bar chart */}
          <div className="glass-card" style={{ padding: 20, marginBottom: 20 }}>
            <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>
              📊 Metric Comparison Across Scenarios
            </h4>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={barData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} />
                <XAxis dataKey="metric"
                  tick={{ fill: TEXT_COLOR, fontSize: 10 }}
                  angle={-20} textAnchor="end" height={50}
                />
                <YAxis tick={{ fill: TEXT_COLOR, fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    background: '#131929', border: '1px solid #1e2d4a',
                    borderRadius: 10, fontSize: '0.78rem', color: '#e8edf7',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '0.75rem', color: TEXT_COLOR, paddingTop: 10 }} />
                {scenarios.map(sc => (
                  <Bar key={sc} dataKey={sc} fill={SCENARIO_COLORS[sc]} radius={[4,4,0,0]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Radar */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 20 }}>
            <div className="glass-card" style={{ padding: 20 }}>
              <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>Multi-Metric Radar</h4>
              <ResponsiveContainer width="100%" height={240}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke={GRID_COLOR} />
                  <PolarAngleAxis dataKey="metric" tick={{ fill: TEXT_COLOR, fontSize: 10 }} />
                  {scenarios.map(sc => (
                    <Radar key={sc} name={sc} dataKey={sc}
                      stroke={SCENARIO_COLORS[sc]} fill={SCENARIO_COLORS[sc]} fillOpacity={0.18} />
                  ))}
                  <Legend wrapperStyle={{ fontSize: '0.72rem', color: TEXT_COLOR }} />
                  <Tooltip contentStyle={{
                    background: '#131929', border: '1px solid #1e2d4a',
                    borderRadius: 10, fontSize: '0.78rem', color: '#e8edf7',
                  }} />
                </RadarChart>
              </ResponsiveContainer>
            </div>

            {/* Solve time comparison */}
            <div className="glass-card" style={{ padding: 20 }}>
              <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>CP-SAT Solve Times</h4>
              <ResponsiveContainer width="100%" height={240}>
                <BarChart
                  data={scenarios.map(sc => ({
                    scenario: sc,
                    time: benchmarkResults[sc].solver_time,
                  }))}
                  margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} />
                  <XAxis dataKey="scenario" tick={{ fill: TEXT_COLOR, fontSize: 11 }} />
                  <YAxis tick={{ fill: TEXT_COLOR, fontSize: 11 }} />
                  <Tooltip
                    formatter={(v) => [`${v.toFixed(3)}s`, 'Solve Time']}
                    contentStyle={{
                      background: '#131929', border: '1px solid #1e2d4a',
                      borderRadius: 10, fontSize: '0.8rem', color: '#e8edf7',
                    }}
                  />
                  <Bar dataKey="time" radius={[6,6,0,0]}>
                    {scenarios.map((sc, i) => (
                      <Cell key={i} fill={SCENARIO_COLORS[sc]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Summary table */}
          <div className="glass-card" style={{ padding: 20 }}>
            <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>📋 Summary Table</h4>
            <div style={{ overflowX: 'auto' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Scenario</th>
                    <th>Status</th>
                    <th>Coverage %</th>
                    <th>Demand</th>
                    <th>Staffed</th>
                    <th>Jain Fairness</th>
                    <th>Workload σ</th>
                    <th>Night σ</th>
                    <th>Solve Time</th>
                    <th>Objective</th>
                  </tr>
                </thead>
                <tbody>
                  {tableRows.map(row => (
                    <tr key={row.scenario}>
                      <td>
                        <span style={{
                          fontWeight: 700, fontSize: '0.85rem',
                          color: SCENARIO_COLORS[row.scenario],
                        }}>{row.scenario}</span>
                      </td>
                      <td>
                        <span style={{
                          fontSize: '0.72rem', fontWeight: 700,
                          color: '#34d399', background: 'rgba(16,185,129,0.12)',
                          padding: '2px 8px', borderRadius: 999,
                        }}>{row.status}</span>
                      </td>
                      <td style={{ fontWeight: 700, color: '#10b981' }}>{row.coverage?.toFixed(1)}%</td>
                      <td>{row.total_demand}</td>
                      <td>{row.covered_demand}</td>
                      <td style={{ color: '#6366f1', fontWeight: 700 }}>{row.jain?.toFixed(4)}</td>
                      <td>{row.workload_std?.toFixed(3)}</td>
                      <td>{row.night_std?.toFixed(3)}</td>
                      <td style={{ color: '#f59e0b', fontWeight: 600, fontFamily: "'JetBrains Mono', monospace" }}>
                        {row.solve_time?.toFixed(3)}s
                      </td>
                      <td style={{ color: 'var(--text-muted)' }}>{row.objective?.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {!hasResults && !loading.benchmark && (
        <div style={{ textAlign: 'center', padding: '48px 0', color: 'var(--text-muted)' }}>
          <TrendingUp size={48} style={{ margin: '0 auto 12px', opacity: 0.3, display: 'block' }} />
          <div style={{ fontSize: '0.95rem' }}>Click "Run Multi-Scenario Benchmark" to compare Low, Normal, and High demand scenarios</div>
        </div>
      )}
    </div>
  )
}

function Kv({ label, value, color }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
      <span style={{ color: 'var(--text-muted)' }}>{label}</span>
      <span style={{ fontWeight: 700, color: color || 'var(--text-primary)' }}>{value}</span>
    </div>
  )
}

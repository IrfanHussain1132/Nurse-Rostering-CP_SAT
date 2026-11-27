import { useState } from 'react'
import { useApp } from '../context/AppContext'
import { SectionHeader, StatCard, Alert, Loader } from '../components/UI'
import ScheduleGrid from '../components/ScheduleGrid'
import { Zap, CheckCircle, XCircle, Clock, Target, ShieldCheck, BarChart2, TableIcon, Grid } from 'lucide-react'

export default function Roster() {
  const {
    problem, schedule, metrics, solverResult,
    timeLimit, setTimeLimit,
    solve, loading, errors,
  } = useApp()

  const [view, setView] = useState('grid') // 'grid' | 'table'

  if (!problem) return (
    <div className="slide-in">
      <SectionHeader title="📅 Generate Roster" subtitle="CP-SAT Exact Schedule Optimization" />
      <Alert type="warning">Please load a problem first on the Dashboard.</Alert>
    </div>
  )

  const SHIFT_FULL = { '-1': 'Off', '0': 'Morning', '1': 'Evening', '2': 'Night' }

  return (
    <div className="slide-in">
      <SectionHeader
        title="📅 Generate Roster"
        subtitle="Click below to execute Google OR-Tools CP-SAT. The solver enforces all hard constraints and optimises the multi-objective fairness function."
      />

      {/* Solver panel */}
      <div className="glass-card" style={{ padding: 24, marginBottom: 20 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 20, flexWrap: 'wrap' }}>
          <div style={{ flex: 1, minWidth: 200 }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontWeight: 600,
              textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 6 }}>
              CP-SAT Time Limit: {timeLimit}s
            </div>
            <input
              type="range"
              className="range-input"
              min={5} max={60} step={5}
              value={timeLimit}
              onChange={e => setTimeLimit(Number(e.target.value))}
            />
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: 2 }}>
              <span>5s</span><span>30s</span><span>60s</span>
            </div>
          </div>

          <button
            className="btn-primary pulse-glow"
            onClick={solve}
            disabled={loading.solve}
            style={{ padding: '12px 28px', fontSize: '0.95rem' }}
          >
            {loading.solve
              ? <><div className="spinner" /> Solving…</>
              : <><Zap size={16} /> Generate CP-SAT Roster</>
            }
          </button>
        </div>

        {loading.solve && (
          <div style={{ marginTop: 16 }}>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: 6 }}>
              Running constraint satisfaction & multi-objective optimisation…
            </div>
            <div style={{ background: 'var(--border)', borderRadius: 999, height: 4, overflow: 'hidden' }}>
              <div className="progress-bar" style={{ width: '100%' }} />
            </div>
          </div>
        )}
      </div>

      {errors.solve && <Alert type="error">{errors.solve}</Alert>}

      {/* Solver results */}
      {solverResult && (
        <>
          {/* Status badges */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5,1fr)', gap: 12, marginBottom: 20 }}>
            <StatCard
              label="Solver Status"
              value={solverResult.status}
              icon={solverResult.is_feasible ? CheckCircle : XCircle}
              color={solverResult.is_feasible ? 'var(--accent-emerald)' : 'var(--accent-rose)'}
            />
            <StatCard
              label="Hard Violations"
              value={metrics?.hard_violations ?? '—'}
              icon={ShieldCheck}
              color={metrics?.hard_violations === 0 ? 'var(--accent-emerald)' : 'var(--accent-rose)'}
            />
            <StatCard
              label="Coverage"
              value={metrics ? `${metrics.coverage_pct}%` : '—'}
              icon={Target}
              color="var(--accent-cyan)"
            />
            <StatCard
              label="Jain Fairness"
              value={metrics ? metrics.jain_fairness_index.toFixed(4) : '—'}
              icon={BarChart2}
              color="var(--accent-purple)"
              sub="1.0 = perfect equality"
            />
            <StatCard
              label="Solve Time"
              value={solverResult.solve_time ? `${solverResult.solve_time.toFixed(2)}s` : '—'}
              icon={Clock}
              color="var(--accent-amber)"
            />
          </div>

          {/* Feasibility banner */}
          {metrics?.hard_violations === 0
            ? <Alert type="success">✅ Zero hard constraint violations! Schedule is strictly feasible.</Alert>
            : <Alert type="error">⚠️ Schedule contains {metrics?.hard_violations} hard constraint violations.</Alert>
          }

          {/* Solver info row */}
          {solverResult.info && (
            <div style={{
              display: 'flex', gap: 16, flexWrap: 'wrap',
              fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: 20,
              padding: '10px 16px',
              background: 'rgba(59,130,246,0.06)',
              borderRadius: 10, border: '1px solid rgba(59,130,246,0.15)',
            }}>
              <span>🌿 Branches: <b style={{ color: 'var(--text-primary)' }}>{solverResult.info.num_branches?.toLocaleString()}</b></span>
              <span>⚡ Conflicts: <b style={{ color: 'var(--text-primary)' }}>{solverResult.info.num_conflicts?.toLocaleString()}</b></span>
              <span>🏆 Objective: <b style={{ color: 'var(--text-primary)' }}>{solverResult.objective_value?.toFixed(1)}</b></span>
              <span>📌 Scenario: <b style={{ color: 'var(--text-primary)' }}>{solverResult.info.scenario}</b></span>
            </div>
          )}

          {/* View toggle */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
            <h3 style={{ fontWeight: 700, fontSize: '1rem' }}>📋 Shift Assignment Matrix</h3>
            <div style={{ display: 'flex', gap: 6 }}>
              <button
                className={view === 'grid' ? 'btn-primary' : 'btn-secondary'}
                onClick={() => setView('grid')}
                style={{ padding: '6px 12px', fontSize: '0.8rem' }}
              >
                <Grid size={13} /> Grid
              </button>
              <button
                className={view === 'table' ? 'btn-primary' : 'btn-secondary'}
                onClick={() => setView('table')}
                style={{ padding: '6px 12px', fontSize: '0.8rem' }}
              >
                <TableIcon size={13} /> Table
              </button>
            </div>
          </div>

          <div className="glass-card" style={{ padding: 16 }}>
            {view === 'grid' ? (
              <ScheduleGrid schedule={schedule} problem={problem} />
            ) : (
              <div style={{ overflowX: 'auto', maxHeight: 480 }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Nurse</th>
                      {Array.from({ length: schedule[0].length }, (_, d) => (
                        <th key={d} style={{ textAlign: 'center' }}>D{d}</th>
                      ))}
                      <th>Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {schedule.map((row, n) => (
                      <tr key={n}>
                        <td style={{ fontWeight: 600 }}>
                          {problem.nurses[n]?.name || `Nurse ${n + 1}`}
                          {problem.nurses[n]?.is_skilled && (
                            <span style={{ marginLeft: 6, fontSize: '0.65rem', color: '#a78bfa', fontWeight: 700 }}>ICU</span>
                          )}
                        </td>
                        {row.map((s, d) => (
                          <td key={d} style={{ textAlign: 'center', fontWeight: 600, fontFamily: "'JetBrains Mono', monospace",
                            color: s === 0 ? '#F6C85F' : s === 1 ? '#6F9FD8' : s === 2 ? '#a78bfa' : 'var(--text-muted)',
                            fontSize: '0.78rem',
                          }}>
                            {SHIFT_FULL[String(s)]}
                          </td>
                        ))}
                        <td style={{ textAlign: 'center', fontWeight: 700, color: 'var(--accent-blue)' }}>
                          {row.filter(s => s >= 0).length}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Violation details */}
          {metrics?.violation_details && (
            <div className="glass-card" style={{ padding: 20, marginTop: 16 }}>
              <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>
                🔍 Hard Constraint Verification
              </h4>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 10 }}>
                {Object.entries(metrics.violation_details).map(([key, val]) => (
                  <div key={key} style={{
                    padding: '10px 14px', borderRadius: 10,
                    background: val === 0 ? 'rgba(16,185,129,0.08)' : 'rgba(244,63,94,0.08)',
                    border: `1px solid ${val === 0 ? 'rgba(16,185,129,0.25)' : 'rgba(244,63,94,0.25)'}`,
                  }}>
                    <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontWeight: 600,
                      textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: 4 }}>
                      {key.replace(/_/g, ' ')}
                    </div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 800,
                      color: val === 0 ? '#34d399' : '#fb7185' }}>
                      {val} {val === 0 ? '✓' : '✗'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {!schedule && !loading.solve && !errors.solve && (
        <div style={{ textAlign: 'center', padding: '48px 0', color: 'var(--text-muted)' }}>
          <Zap size={48} style={{ margin: '0 auto 12px', opacity: 0.3, display: 'block' }} />
          <div style={{ fontSize: '0.95rem' }}>Click "Generate CP-SAT Roster" to solve the schedule</div>
        </div>
      )}
    </div>
  )
}

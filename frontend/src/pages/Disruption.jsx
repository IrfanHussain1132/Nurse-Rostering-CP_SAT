import { useState } from 'react'
import { useApp } from '../context/AppContext'
import { SectionHeader, StatCard, Alert, Label } from '../components/UI'
import ScheduleGrid from '../components/ScheduleGrid'
import { Wrench, Clock, Activity, ShieldCheck, GitCompare } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, Legend,
} from 'recharts'

const GRID_COLOR = '#1e2d4a'
const TEXT_COLOR = '#8899bb'

export default function Disruption() {
  const {
    problem, schedule, metrics,
    repairedSchedule, repairMetrics, repairMeta, changedMask, rebuildMeta,
    repair, loading, errors,
  } = useApp()

  const [disruptType, setDisruptType] = useState('single_absence')
  const [todayOp, setTodayOp] = useState(4)
  const [nurseId, setNurseId] = useState('')
  const [absenceDay, setAbsenceDay] = useState(7)
  const [surgeDay, setSurgeDay] = useState(6)
  const [runFull, setRunFull] = useState(true)

  if (!problem) return (
    <div className="slide-in">
      <SectionHeader title="🔧 Disruption & Repair" subtitle="Localized Schedule Repair vs Full Re-plan" />
      <Alert type="warning">Please load a problem on the Dashboard first.</Alert>
    </div>
  )
  if (!schedule) return (
    <div className="slide-in">
      <SectionHeader title="🔧 Disruption & Repair" subtitle="Localized Schedule Repair vs Full Re-plan" />
      <Alert type="warning">Please generate a roster first in the "Generate Roster" tab.</Alert>
    </div>
  )

  const defaultNurse = problem.nurse_ids[4] || problem.nurse_ids[0]

  const handleRepair = () => {
    repair({
      disrupt_type: disruptType,
      today_op: todayOp,
      affected_nurse_id: nurseId || defaultNurse,
      absence_day: absenceDay,
      surge_day: surgeDay,
      run_full_comparison: runFull,
    })
  }

  const comparisonData = rebuildMeta && repairMeta ? [
    {
      name: 'Solve Time (s)',
      'Localized Repair': repairMeta.time || 0,
      'Full Re-plan': rebuildMeta.time || 0,
    },
    {
      name: 'Changed Assignments',
      'Localized Repair': repairMeta.changed_assignments || 0,
      'Full Re-plan': rebuildMeta.changed_assignments || 0,
    },
    {
      name: 'Disruption %',
      'Localized Repair': repairMeta.disruption_pct || 0,
      'Full Re-plan': rebuildMeta.disruption_pct || 0,
    },
  ] : []

  return (
    <div className="slide-in">
      <SectionHeader
        title="🔧 Disruption & Repair"
        subtitle="Simulate operational disruptions and observe how Localized CP-SAT Repair patches the schedule with minimal changes."
      />

      {/* Config panel */}
      <div className="glass-card" style={{ padding: 24, marginBottom: 20 }}>
        <h3 style={{ fontWeight: 700, marginBottom: 18, fontSize: '1rem' }}>Disruption Configuration</h3>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px,1fr))', gap: 16, marginBottom: 16 }}>
          <div>
            <Label>Disruption Type</Label>
            <select
              className="select-input"
              value={disruptType}
              onChange={e => setDisruptType(e.target.value)}
            >
              <option value="single_absence">Single Nurse Absence</option>
              <option value="multiple_absences">Multiple Nurse Absences (N03 + N10)</option>
              <option value="demand_surge">Demand Surge</option>
            </select>
          </div>

          <div>
            <Label>Operational Day (Today = Day)</Label>
            <input
              type="number"
              className="num-input"
              min={0} max={problem.num_days - 2}
              value={todayOp}
              onChange={e => setTodayOp(Number(e.target.value))}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 3 }}>
              Days before this are frozen
            </div>
          </div>

          {disruptType === 'single_absence' && (
            <>
              <div>
                <Label>Absent Nurse</Label>
                <select
                  className="select-input"
                  value={nurseId || defaultNurse}
                  onChange={e => setNurseId(e.target.value)}
                >
                  {problem.nurse_ids.map(id => (
                    <option key={id} value={id}>{id} — {problem.nurses[problem.nurse_ids.indexOf(id)]?.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <Label>Absence Day</Label>
                <input
                  type="number"
                  className="num-input"
                  min={todayOp} max={problem.num_days - 1}
                  value={absenceDay}
                  onChange={e => setAbsenceDay(Number(e.target.value))}
                />
              </div>
            </>
          )}

          {disruptType === 'multiple_absences' && (
            <div style={{ padding: '10px 14px', borderRadius: 10,
              background: 'rgba(244,63,94,0.08)', border: '1px solid rgba(244,63,94,0.2)',
              fontSize: '0.8rem', color: '#fb7185', alignSelf: 'end',
            }}>
              N03 absent days {todayOp+2}–{todayOp+3}<br />
              N10 absent day {todayOp+3}
            </div>
          )}

          {disruptType === 'demand_surge' && (
            <div>
              <Label>Surge Day</Label>
              <input
                type="number"
                className="num-input"
                min={todayOp} max={problem.num_days - 1}
                value={surgeDay}
                onChange={e => setSurgeDay(Number(e.target.value))}
              />
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 3 }}>
                +2 Morning, +1 Evening staff required
              </div>
            </div>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 20, flexWrap: 'wrap' }}>
          <label className="checkbox-label">
            <input type="checkbox" checked={runFull} onChange={e => setRunFull(e.target.checked)} />
            Run Full Re-plan (CP-SAT) for comparison
          </label>
          <button
            className="btn-primary"
            onClick={handleRepair}
            disabled={loading.repair}
            style={{ marginLeft: 'auto' }}
          >
            {loading.repair
              ? <><div className="spinner" /> Repairing…</>
              : <><Wrench size={14} /> Repair Schedule</>
            }
          </button>
        </div>
      </div>

      {errors.repair && <Alert type="error">{errors.repair}</Alert>}

      {/* Repair results */}
      {repairedSchedule && repairMetrics && repairMeta && (
        <>
          {/* Metrics row */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12, marginBottom: 20 }}>
            <StatCard
              label="Changed Assignments"
              value={`${repairMetrics.changed_assignments} shifts`}
              sub={`${repairMetrics.disruption_pct}% disruption`}
              icon={Activity}
              color="var(--accent-amber)"
            />
            <StatCard
              label="Repair Solve Time"
              value={`${repairMeta.time?.toFixed(2)}s`}
              icon={Clock}
              color="var(--accent-cyan)"
            />
            <StatCard
              label="Window / Margin"
              value={repairMeta.margin_used != null ? `±${repairMeta.margin_used} days` : repairMeta.strategy}
              icon={GitCompare}
              color="var(--accent-purple)"
              sub={repairMeta.fallback_used ? 'Fallback used' : 'Localized'}
            />
            <StatCard
              label="Hard Violations"
              value={repairMetrics.hard_violations}
              icon={ShieldCheck}
              color={repairMetrics.hard_violations === 0 ? 'var(--accent-emerald)' : 'var(--accent-rose)'}
            />
          </div>

          {repairMeta.fallback_used
            ? <Alert type="warning">⚠️ Localized repair failed — fallback to full re-plan was used.</Alert>
            : <Alert type="success">✅ Localized repair successful using strategy: {repairMeta.strategy}</Alert>
          }

          {/* Comparison chart */}
          {comparisonData.length > 0 && (
            <div className="glass-card" style={{ padding: 20, marginBottom: 20 }}>
              <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>
                ⚡ Localized Repair vs Full Re-plan
              </h4>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={comparisonData} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} />
                  <XAxis dataKey="name" tick={{ fill: TEXT_COLOR, fontSize: 11 }} />
                  <YAxis tick={{ fill: TEXT_COLOR, fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      background: '#131929', border: '1px solid #1e2d4a',
                      borderRadius: 10, fontSize: '0.8rem', color: '#e8edf7',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '0.75rem', color: TEXT_COLOR }} />
                  <Bar dataKey="Localized Repair" fill="#10b981" radius={[4,4,0,0]} />
                  <Bar dataKey="Full Re-plan" fill="#f43f5e" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 8, textAlign: 'center' }}>
                Lower is better for all metrics — Localized Repair preserves roster stability
              </div>
            </div>
          )}

          {/* Repaired schedule grid */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
            <h3 style={{ fontWeight: 700, fontSize: '1rem' }}>
              🔄 Repaired Roster <span style={{ fontSize: '0.75rem', color: 'var(--accent-amber)', fontWeight: 500 }}>(🟡 = changed assignments)</span>
            </h3>
          </div>
          <div className="glass-card" style={{ padding: 16 }}>
            <ScheduleGrid schedule={repairedSchedule} problem={problem} changedMask={changedMask} />
          </div>

          {/* Repair meta details */}
          <div className="glass-card" style={{ padding: 20, marginTop: 16 }}>
            <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>Repair Engine Details</h4>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px,1fr))', gap: 10 }}>
              {Object.entries(repairMeta).map(([k, v]) => (
                <div key={k} style={{
                  padding: '8px 14px', borderRadius: 8,
                  background: 'var(--bg-secondary)', border: '1px solid var(--border)',
                }}>
                  <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontWeight: 600,
                    textTransform: 'uppercase', marginBottom: 2 }}>{k.replace(/_/g, ' ')}</div>
                  <div style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                    {JSON.stringify(v)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

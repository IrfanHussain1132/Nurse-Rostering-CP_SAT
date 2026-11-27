import { useApp } from '../context/AppContext'
import { SectionHeader, StatCard, Alert } from '../components/UI'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, ReferenceLine, RadarChart,
  PolarGrid, PolarAngleAxis, Radar, Legend,
} from 'recharts'
import { BarChart2, Moon, CalendarCheck, Scale } from 'lucide-react'

const CHART_BG = 'transparent'
const GRID_COLOR = '#1e2d4a'
const TEXT_COLOR = '#8899bb'

function NurseBarChart({ data, dataKey, label, color }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} />
        <XAxis dataKey="name" tick={{ fill: TEXT_COLOR, fontSize: 10 }} />
        <YAxis tick={{ fill: TEXT_COLOR, fontSize: 10 }} />
        <Tooltip
          contentStyle={{
            background: '#131929', border: '1px solid #1e2d4a',
            borderRadius: 10, color: '#e8edf7', fontSize: '0.8rem',
          }}
          cursor={{ fill: 'rgba(59,130,246,0.08)' }}
        />
        <Bar dataKey={dataKey} name={label} radius={[4, 4, 0, 0]}>
          {data.map((_, i) => (
            <Cell key={i} fill={color} fillOpacity={0.8 - i * 0.01} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export default function Fairness() {
  const { problem, schedule, metrics } = useApp()

  if (!schedule || !metrics) return (
    <div className="slide-in">
      <SectionHeader title="📊 Fairness & Metrics" subtitle="Equity, workload, and quality analysis" />
      <Alert type="warning">Please generate a roster first in the "Generate Roster" tab.</Alert>
    </div>
  )

  const nurseNames = problem.nurses.map(n => n.name.replace('Nurse ', ''))
  const totalShifts = metrics.total_shifts_per_nurse
  const nightShifts = metrics.night_shifts_per_nurse
  const weekendShifts = metrics.weekend_shifts_per_nurse

  const totalData = nurseNames.map((name, i) => ({ name, Total: totalShifts[i] }))
  const nightData = nurseNames.map((name, i) => ({ name, Night: nightShifts[i] }))
  const weekendData = nurseNames.map((name, i) => ({ name, Weekend: weekendShifts[i] }))

  // Radar data for top 6 nurses
  const radarData = nurseNames.slice(0, 6).map((name, i) => ({
    nurse: name,
    Total: totalShifts[i] || 0,
    Night: nightShifts[i] || 0,
    Weekend: weekendShifts[i] || 0,
  }))

  const jain = metrics.jain_fairness_index
  const jainColor = jain > 0.95 ? 'var(--accent-emerald)' : jain > 0.85 ? 'var(--accent-amber)' : 'var(--accent-rose)'

  return (
    <div className="slide-in">
      <SectionHeader
        title="📊 Fairness & Metrics"
        subtitle="Workload equity, night-shift distribution, and constraint satisfaction analysis"
      />

      {/* KPI row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 14, marginBottom: 24 }}>
        <StatCard
          label="Jain's Fairness Index"
          value={jain.toFixed(4)}
          sub="1.0 = perfect equality"
          icon={Scale}
          color={jainColor}
        />
        <StatCard
          label="Workload Std Dev"
          value={`${metrics.std_total_shifts.toFixed(2)} shifts`}
          icon={BarChart2}
          color="var(--accent-blue)"
        />
        <StatCard
          label="Night-Shift Std Dev"
          value={`${metrics.std_night_shifts.toFixed(2)} shifts`}
          icon={Moon}
          color="var(--accent-purple)"
        />
        <StatCard
          label="Weekend Std Dev"
          value={`${metrics.std_weekend_shifts.toFixed(2)} shifts`}
          icon={CalendarCheck}
          color="var(--accent-indigo)"
        />
      </div>

      {/* Jain index gauge */}
      <div className="glass-card" style={{ padding: 20, marginBottom: 20 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
          <span style={{ fontWeight: 600, fontSize: '0.875rem' }}>Jain's Fairness Index</span>
          <span style={{ fontWeight: 800, fontSize: '1.2rem', color: jainColor }}>{jain.toFixed(4)}</span>
        </div>
        <div style={{ height: 8, background: 'var(--border)', borderRadius: 999, overflow: 'hidden' }}>
          <div style={{
            height: '100%', width: `${jain * 100}%`,
            background: `linear-gradient(90deg, var(--accent-rose), var(--accent-amber), var(--accent-emerald))`,
            borderRadius: 999, transition: 'width 0.8s ease',
          }} />
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.68rem', color: 'var(--text-muted)', marginTop: 4 }}>
          <span>0 (Unfair)</span>
          <span>0.5</span>
          <span>1.0 (Perfect)</span>
        </div>
      </div>

      {/* Charts row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 16 }}>
        <div className="glass-card" style={{ padding: 20 }}>
          <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem', color: '#F6C85F' }}>
            Total Shifts per Nurse
          </h4>
          <NurseBarChart data={totalData} dataKey="Total" label="Total Shifts" color="#3b82f6" />
        </div>
        <div className="glass-card" style={{ padding: 20 }}>
          <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem', color: '#a78bfa' }}>
            Night Shifts per Nurse
          </h4>
          <NurseBarChart data={nightData} dataKey="Night" label="Night Shifts" color="#8b5cf6" />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 16 }}>
        <div className="glass-card" style={{ padding: 20 }}>
          <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem', color: '#6F9FD8' }}>
            Weekend Shifts per Nurse
          </h4>
          <NurseBarChart data={weekendData} dataKey="Weekend" label="Weekend Shifts" color="#06b6d4" />
        </div>

        {/* Radar chart */}
        <div className="glass-card" style={{ padding: 20 }}>
          <h4 style={{ fontWeight: 700, marginBottom: 14, fontSize: '0.9rem' }}>
            Workload Profile (First 6 Nurses)
          </h4>
          <ResponsiveContainer width="100%" height={260}>
            <RadarChart data={radarData}>
              <PolarGrid stroke={GRID_COLOR} />
              <PolarAngleAxis dataKey="nurse" tick={{ fill: TEXT_COLOR, fontSize: 10 }} />
              <Radar name="Total" dataKey="Total" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.25} />
              <Radar name="Night" dataKey="Night" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.2} />
              <Radar name="Weekend" dataKey="Weekend" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.2} />
              <Legend wrapperStyle={{ fontSize: '0.72rem', color: TEXT_COLOR }} />
              <Tooltip
                contentStyle={{
                  background: '#131929', border: '1px solid #1e2d4a',
                  borderRadius: 10, fontSize: '0.78rem', color: '#e8edf7',
                }}
              />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Summary stats */}
      <div className="glass-card" style={{ padding: 20 }}>
        <h4 style={{ fontWeight: 700, marginBottom: 16, fontSize: '0.9rem' }}>📋 Summary Statistics</h4>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px,1fr))', gap: 12 }}>
          {[
            { label: 'Coverage', value: `${metrics.coverage_pct}%`, color: 'var(--accent-emerald)' },
            { label: 'Total Required', value: metrics.total_demand, color: 'var(--text-primary)' },
            { label: 'Total Staffed', value: metrics.covered_demand, color: 'var(--accent-cyan)' },
            { label: 'Overstaffing', value: `${metrics.overstaff} slots`, color: 'var(--accent-amber)' },
            { label: 'Min Shifts', value: metrics.shifts_min, color: 'var(--text-primary)' },
            { label: 'Max Shifts', value: metrics.shifts_max, color: 'var(--text-primary)' },
            { label: 'Hard Violations', value: metrics.hard_violations,
              color: metrics.hard_violations === 0 ? 'var(--accent-emerald)' : 'var(--accent-rose)' },
            { label: 'Objective Score', value: metrics.objective_value?.toFixed(1), color: 'var(--accent-blue)' },
          ].map(({ label, value, color }) => (
            <div key={label} style={{
              padding: '12px 16px', borderRadius: 10,
              background: 'var(--bg-secondary)', border: '1px solid var(--border)',
            }}>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontWeight: 600,
                textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 6 }}>
                {label}
              </div>
              <div style={{ fontSize: '1.2rem', fontWeight: 800, color }}>{value}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

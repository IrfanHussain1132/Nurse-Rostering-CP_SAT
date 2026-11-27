import { NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard, CalendarDays, BarChart3,
  Wrench, TrendingUp, Activity, Cpu, ChevronRight
} from 'lucide-react'
import { useApp } from '../context/AppContext'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard', sub: 'Overview & Setup' },
  { to: '/roster', icon: CalendarDays, label: 'Generate Roster', sub: 'CP-SAT Solver' },
  { to: '/fairness', icon: BarChart3, label: 'Fairness & Metrics', sub: 'Equity Analysis' },
  { to: '/disruption', icon: Wrench, label: 'Disruption & Repair', sub: 'Localized Repair' },
  { to: '/benchmark', icon: TrendingUp, label: 'Scenario Comparison', sub: 'Multi-Scenario' },
]

export default function Sidebar() {
  const { problem, schedule } = useApp()
  const loc = useLocation()

  return (
    <aside style={{
      width: 240,
      minHeight: '100vh',
      background: 'var(--bg-secondary)',
      borderRight: '1px solid var(--border)',
      display: 'flex',
      flexDirection: 'column',
      padding: '20px 12px',
      flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{ padding: '8px 8px 24px', borderBottom: '1px solid var(--border)', marginBottom: 16 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{
            width: 36, height: 36, borderRadius: 10,
            background: 'linear-gradient(135deg, #3b82f6, #6366f1)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 18, flexShrink: 0,
          }}>🏥</div>
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--text-primary)' }}>
              NurseRoster
            </div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>CP-SAT Engine</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 4 }}>
        {navItems.map(({ to, icon: Icon, label, sub }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <Icon size={16} style={{ flexShrink: 0 }} />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 500 }}>{label}</div>
              <div style={{ fontSize: '0.7rem', opacity: 0.65, marginTop: 1 }}>{sub}</div>
            </div>
          </NavLink>
        ))}
      </nav>

      {/* Status panel */}
      <div style={{
        borderTop: '1px solid var(--border)',
        paddingTop: 14,
        marginTop: 8,
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
      }}>
        <StatusRow label="Backend" ok color="#10b981" />
        <StatusRow label="Problem" ok={!!problem} />
        <StatusRow label="Schedule" ok={!!schedule} />
        {problem && (
          <div style={{
            background: 'rgba(59,130,246,0.08)',
            border: '1px solid rgba(59,130,246,0.2)',
            borderRadius: 8,
            padding: '8px 10px',
            marginTop: 4,
          }}>
            <div style={{ fontSize: '0.7rem', color: 'var(--accent-blue)', fontWeight: 600 }}>
              {problem.scenario_name} Scenario
            </div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 3 }}>
              {problem.num_nurses} nurses · {problem.num_days} days
            </div>
          </div>
        )}
      </div>

      {/* Engine label */}
      <div style={{
        marginTop: 12, paddingTop: 12,
        borderTop: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', gap: 6,
        color: 'var(--text-muted)', fontSize: '0.7rem',
      }}>
        <Cpu size={11} />
        Google OR-Tools CP-SAT
      </div>
    </aside>
  )
}

function StatusRow({ label, ok, color }) {
  const c = ok ? (color || '#10b981') : '#4a5d80'
  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.75rem' }}>
      <span style={{ color: 'var(--text-muted)' }}>{label}</span>
      <span style={{ color: c, fontWeight: 600 }}>{ok ? '● Ready' : '○ Pending'}</span>
    </div>
  )
}

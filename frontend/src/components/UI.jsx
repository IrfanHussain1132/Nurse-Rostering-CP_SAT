import { SHIFT_LABELS, SHIFT_COLORS } from '../api'

export function ShiftCell({ value, changed = false }) {
  const key = String(value)
  const cfg = SHIFT_COLORS[key] || SHIFT_COLORS['-1']
  return (
    <div
      className="schedule-cell"
      style={{
        background: cfg.cell,
        color: cfg.text,
        outline: changed ? '2px solid #f59e0b' : 'none',
        outlineOffset: changed ? '-2px' : 0,
        position: 'relative',
      }}
      title={changed ? '🔄 Changed' : ''}
    >
      {SHIFT_LABELS[key]}
      {changed && (
        <span style={{
          position: 'absolute', top: -4, right: -4,
          width: 8, height: 8, borderRadius: '50%',
          background: '#f59e0b', border: '1px solid var(--bg-card)',
        }} />
      )}
    </div>
  )
}

export function ShiftBadge({ value }) {
  const key = String(value)
  const cfg = SHIFT_COLORS[key] || SHIFT_COLORS['-1']
  const labels = { '-1': 'Off', '0': 'Morning', '1': 'Evening', '2': 'Night' }
  return (
    <span
      className={cfg.bg}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        padding: '2px 8px',
        borderRadius: 999,
        fontSize: '0.72rem',
        fontWeight: 600,
      }}
    >
      {labels[key]}
    </span>
  )
}

export function StatCard({ label, value, sub, icon: Icon, color = 'var(--accent-blue)' }) {
  return (
    <div className="stat-card">
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
        <div>
          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontWeight: 600,
            textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 6 }}>
            {label}
          </div>
          <div style={{ fontSize: '1.5rem', fontWeight: 800, color, fontVariantNumeric: 'tabular-nums' }}>
            {value}
          </div>
          {sub && <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginTop: 4 }}>{sub}</div>}
        </div>
        {Icon && (
          <div style={{
            width: 36, height: 36, borderRadius: 10,
            background: `${color}18`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color, flexShrink: 0,
          }}>
            <Icon size={18} />
          </div>
        )}
      </div>
    </div>
  )
}

export function Loader({ text = 'Processing…' }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '12px 0', color: 'var(--text-secondary)' }}>
      <div className="spinner" />
      <span style={{ fontSize: '0.875rem' }}>{text}</span>
    </div>
  )
}

export function Alert({ type = 'info', children }) {
  return (
    <div className={`alert alert-${type}`}>
      <span>{children}</span>
    </div>
  )
}

export function SectionHeader({ title, subtitle }) {
  return (
    <div style={{ marginBottom: 20 }}>
      <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>{title}</h2>
      {subtitle && <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: 4 }}>{subtitle}</p>}
    </div>
  )
}

export function Label({ children }) {
  return (
    <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)',
      textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 6 }}>
      {children}
    </div>
  )
}

export function WeightRow({ label, value, color = 'var(--accent-blue)' }) {
  const max = 25
  const pct = Math.min(100, (value / max) * 100)
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
        <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{label}</span>
        <span style={{ fontSize: '0.8rem', fontWeight: 700, color }}>{value}</span>
      </div>
      <div style={{ height: 4, background: 'var(--border)', borderRadius: 2 }}>
        <div style={{ height: '100%', width: `${pct}%`, background: color, borderRadius: 2, transition: 'width 0.4s' }} />
      </div>
    </div>
  )
}

import { ShiftCell } from './UI'

export default function ScheduleGrid({ schedule, problem, changedMask = null }) {
  if (!schedule || !problem) return null

  const numNurses = schedule.length
  const numDays = schedule[0].length

  const isWeekend = (d) => d % 7 === 5 || d % 7 === 6

  return (
    <div style={{ overflowX: 'auto', overflowY: 'auto', maxHeight: 520 }}>
      <table style={{ borderCollapse: 'collapse', minWidth: 'max-content' }}>
        <thead>
          <tr>
            <th style={{
              position: 'sticky', left: 0, zIndex: 2,
              background: 'var(--bg-secondary)',
              padding: '8px 14px',
              borderBottom: '1px solid var(--border)',
              fontSize: '0.72rem', color: 'var(--text-muted)',
              textAlign: 'left', fontWeight: 700,
              textTransform: 'uppercase', letterSpacing: '0.05em',
              minWidth: 120,
            }}>Nurse</th>
            {Array.from({ length: numDays }, (_, d) => (
              <th key={d} style={{
                padding: '8px 4px',
                background: isWeekend(d) ? 'rgba(139,92,246,0.08)' : 'var(--bg-secondary)',
                borderBottom: '1px solid var(--border)',
                fontSize: '0.7rem',
                color: isWeekend(d) ? '#a78bfa' : 'var(--text-muted)',
                fontWeight: 600,
                textAlign: 'center',
                minWidth: 48,
              }}>
                <div>D{d}</div>
                <div style={{ fontSize: '0.62rem', opacity: 0.7 }}>
                  {isWeekend(d) ? 'WE' : 'WD'}
                </div>
              </th>
            ))}
            <th style={{
              padding: '8px 10px',
              background: 'var(--bg-secondary)',
              borderBottom: '1px solid var(--border)',
              fontSize: '0.72rem', color: 'var(--text-muted)',
              fontWeight: 700, textAlign: 'center',
            }}>Shifts</th>
          </tr>
        </thead>
        <tbody>
          {schedule.map((row, n) => {
            const totalShifts = row.filter(s => s >= 0).length
            const nights = row.filter(s => s === 2).length
            const isICU = problem.nurses[n]?.is_skilled

            return (
              <tr key={n} style={{ borderBottom: '1px solid rgba(30,45,74,0.4)' }}>
                <td style={{
                  position: 'sticky', left: 0, zIndex: 1,
                  background: 'var(--bg-card)',
                  padding: '6px 14px',
                  borderRight: '1px solid var(--border)',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <div style={{
                      width: 24, height: 24, borderRadius: '50%',
                      background: isICU
                        ? 'linear-gradient(135deg,#6366f1,#8b5cf6)'
                        : 'linear-gradient(135deg,#1e2d4a,#263550)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: '0.6rem', fontWeight: 700, color: isICU ? 'white' : 'var(--text-muted)',
                      flexShrink: 0,
                    }}>
                      {problem.nurses[n]?.nurse_id?.replace('N', '') || n + 1}
                    </div>
                    <div>
                      <div style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-primary)', whiteSpace: 'nowrap' }}>
                        {problem.nurses[n]?.name || `Nurse ${n + 1}`}
                      </div>
                      {isICU && (
                        <div style={{ fontSize: '0.62rem', color: '#a78bfa', fontWeight: 600 }}>ICU</div>
                      )}
                    </div>
                  </div>
                </td>
                {row.map((shift, d) => (
                  <td key={d} style={{
                    padding: '4px',
                    background: isWeekend(d) ? 'rgba(139,92,246,0.04)' : 'transparent',
                    textAlign: 'center',
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'center' }}>
                      <ShiftCell
                        value={shift}
                        changed={changedMask ? changedMask[n]?.[d] : false}
                      />
                    </div>
                  </td>
                ))}
                <td style={{ textAlign: 'center', padding: '6px 10px' }}>
                  <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--accent-blue)' }}>
                    {totalShifts}
                  </div>
                  <div style={{ fontSize: '0.62rem', color: 'var(--text-muted)' }}>
                    {nights}N
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

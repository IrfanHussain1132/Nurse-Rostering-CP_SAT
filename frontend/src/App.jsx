import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AppProvider } from './context/AppContext'
import Sidebar from './components/Sidebar'
import Dashboard from './pages/Dashboard'
import Roster from './pages/Roster'
import Fairness from './pages/Fairness'
import Disruption from './pages/Disruption'
import Benchmark from './pages/Benchmark'

export default function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <div style={{ display: 'flex', minHeight: '100vh' }}>
          <Sidebar />
          <main style={{
            flex: 1,
            padding: '28px 32px',
            overflowY: 'auto',
            minWidth: 0,
          }}>
            {/* Background orbs for depth */}
            <div style={{
              position: 'fixed', top: -200, right: -200,
              width: 600, height: 600,
              borderRadius: '50%',
              background: 'radial-gradient(circle, rgba(59,130,246,0.06) 0%, transparent 70%)',
              pointerEvents: 'none', zIndex: 0,
            }} />
            <div style={{
              position: 'fixed', bottom: -150, left: 100,
              width: 500, height: 500,
              borderRadius: '50%',
              background: 'radial-gradient(circle, rgba(99,102,241,0.05) 0%, transparent 70%)',
              pointerEvents: 'none', zIndex: 0,
            }} />

            <div style={{ position: 'relative', zIndex: 1, maxWidth: 1400, margin: '0 auto' }}>
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/roster" element={<Roster />} />
                <Route path="/fairness" element={<Fairness />} />
                <Route path="/disruption" element={<Disruption />} />
                <Route path="/benchmark" element={<Benchmark />} />
              </Routes>
            </div>
          </main>
        </div>
      </AppProvider>
    </BrowserRouter>
  )
}

import { Routes, Route, NavLink } from 'react-router-dom'
import Home from './pages/Home'
import InvokeStream from './pages/InvokeStream'
import StructuredOutput from './pages/StructuredOutput'
import AgentTools from './pages/AgentTools'
import MemoryChat from './pages/MemoryChat'
import PIIMasking from './pages/PIIMasking'

const NAV = [
  { path: '/',              label: '홈',              badge: null },
  { path: '/invoke-stream', label: 'invoke / stream', badge: 'NB01' },
  { path: '/structured',    label: 'Structured Output', badge: 'NB02' },
  { path: '/agent',         label: 'Tool & Agent',    badge: 'NB03' },
  { path: '/memory',        label: 'Memory Chat',     badge: 'NB03' },
  { path: '/pii',           label: 'PII 마스킹',      badge: 'NB04' },
]

export default function App() {
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h2>LangChain Demo</h2>
          <p>Week 01 실습 데모</p>
        </div>
        <nav className="sidebar-nav">
          <div className="nav-section">
            <div className="nav-label">메뉴</div>
            {NAV.map(n => (
              <NavLink
                key={n.path}
                to={n.path}
                end={n.path === '/'}
                className={({ isActive }) => 'nav-item' + (isActive ? ' active' : '')}
              >
                <span>{n.label}</span>
                {n.badge && <span className="nav-badge">{n.badge}</span>}
              </NavLink>
            ))}
          </div>
          <div className="divider" />
          <div className="nav-section">
            <div className="nav-label">API 서버</div>
            <div style={{ padding: '6px 8px', fontSize: 11, color: 'var(--text-muted)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span className="status-dot green" />
                FastAPI
              </div>
              <div style={{ color: 'var(--text-dim)', marginTop: 3 }}>localhost:8000</div>
            </div>
          </div>
        </nav>
      </aside>

      <main className="main-content">
        <Routes>
          <Route path="/"              element={<Home />} />
          <Route path="/invoke-stream" element={<InvokeStream />} />
          <Route path="/structured"    element={<StructuredOutput />} />
          <Route path="/agent"         element={<AgentTools />} />
          <Route path="/memory"        element={<MemoryChat />} />
          <Route path="/pii"           element={<PIIMasking />} />
        </Routes>
      </main>
    </div>
  )
}

import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Brain, Zap, Activity, Settings, ChevronRight, Cpu, Network } from 'lucide-react'
import ChatInterface from './components/ChatInterface'
import ExpertRouteVisualizer from './components/ExpertRouteVisualizer'
import ConfidenceDashboard from './components/ConfidenceDashboard'

const API_BASE = '/api'

export default function App() {
  const [modelStatus, setModelStatus] = useState(null)
  const [activeSession, setActiveSession] = useState(null)
  const [sidebarTab, setSidebarTab] = useState('routes') // 'routes' | 'confidence'
  const [isLoadingStatus, setIsLoadingStatus] = useState(true)

  // Fetch model status on mount
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await fetch(`${API_BASE}/model/status`)
        if (res.ok) setModelStatus(await res.json())
      } catch (err) {
        setModelStatus({ mode: 'demo', initialized: true, model_id: 'HPEA Demo Mode' })
      } finally {
        setIsLoadingStatus(false)
      }
    }
    fetchStatus()
  }, [])

  return (
    <div className="min-h-screen bg-surface-900 bg-mesh flex flex-col">
      {/* ── Header ── */}
      <header className="flex-none border-b border-surface-700 glass sticky top-0 z-50">
        <div className="max-w-screen-2xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          {/* Logo */}
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 to-accent-cyan flex items-center justify-center shadow-glow-purple">
                <Brain className="w-5 h-5 text-white" />
              </div>
              <div className="absolute -top-0.5 -right-0.5 w-3 h-3 rounded-full bg-accent-green animate-pulse" />
            </div>
            <div>
              <h1 className="text-base font-black tracking-tight glow-text">HPEA</h1>
              <p className="text-[10px] text-slate-500 leading-tight">Hyper-Parallel Expert Aggregation</p>
            </div>
          </div>

          {/* Status Bar */}
          <div className="hidden md:flex items-center gap-3">
            {!isLoadingStatus && modelStatus && (
              <>
                <StatusPill
                  icon={<Cpu className="w-3 h-3" />}
                  label={modelStatus.mode?.toUpperCase() || 'DEMO'}
                  color={modelStatus.mode === 'demo' ? 'amber' : 'green'}
                />
                <StatusPill
                  icon={<Network className="w-3 h-3" />}
                  label={`${modelStatus.num_routes || 4} Routes`}
                  color="purple"
                />
                <StatusPill
                  icon={<Activity className="w-3 h-3" />}
                  label={modelStatus.aggregation_method || 'weighted_vote'}
                  color="cyan"
                />
              </>
            )}
          </div>

          {/* Version badge */}
          <div className="flex items-center gap-2">
            <span className="badge bg-surface-600 text-slate-400 border border-surface-400">
              v1.0 Prototype
            </span>
          </div>
        </div>
      </header>

      {/* ── Main Layout ── */}
      <div className="flex-1 flex overflow-hidden max-w-screen-2xl mx-auto w-full">
        {/* Chat Panel */}
        <main className="flex-1 flex flex-col min-w-0">
          <ChatInterface
            apiBase={API_BASE}
            onSessionUpdate={setActiveSession}
          />
        </main>

        {/* Right Sidebar */}
        <aside className="hidden lg:flex flex-col w-96 xl:w-[420px] border-l border-surface-700 flex-none">
          {/* Sidebar Tab Bar */}
          <div className="flex border-b border-surface-700 flex-none">
            {[
              { id: 'routes', label: 'Expert Routes', icon: <Network className="w-3.5 h-3.5" /> },
              { id: 'confidence', label: 'Confidence', icon: <Activity className="w-3.5 h-3.5" /> },
            ].map(tab => (
              <button
                key={tab.id}
                id={`sidebar-tab-${tab.id}`}
                onClick={() => setSidebarTab(tab.id)}
                className={`flex-1 flex items-center justify-center gap-1.5 py-3.5 text-xs font-semibold transition-all duration-200 ${
                  sidebarTab === tab.id
                    ? 'text-brand-300 border-b-2 border-brand-400 bg-brand-500/5'
                    : 'text-slate-500 hover:text-slate-300 border-b-2 border-transparent'
                }`}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>

          {/* Sidebar Content */}
          <div className="flex-1 overflow-y-auto p-4">
            <AnimatePresence mode="wait">
              {sidebarTab === 'routes' ? (
                <motion.div
                  key="routes"
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -10 }}
                  transition={{ duration: 0.2 }}
                >
                  <ExpertRouteVisualizer session={activeSession} />
                </motion.div>
              ) : (
                <motion.div
                  key="confidence"
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -10 }}
                  transition={{ duration: 0.2 }}
                >
                  <ConfidenceDashboard session={activeSession} />
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Model Info Footer */}
          {modelStatus && (
            <div className="flex-none border-t border-surface-700 p-3">
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span className="truncate max-w-[200px]">{modelStatus.model_id}</span>
                <span>{modelStatus.vram_gb > 0 ? `${modelStatus.vram_gb.toFixed(1)}GB VRAM` : 'CPU'}</span>
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  )
}

function StatusPill({ icon, label, color }) {
  const colors = {
    green:  'bg-accent-green/10 text-accent-green border-accent-green/20',
    amber:  'bg-accent-amber/10 text-accent-amber border-accent-amber/20',
    purple: 'bg-brand-500/10 text-brand-300 border-brand-500/20',
    cyan:   'bg-accent-cyan/10 text-accent-cyan border-accent-cyan/20',
  }

  return (
    <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold border ${colors[color]}`}>
      {icon}
      {label}
    </div>
  )
}

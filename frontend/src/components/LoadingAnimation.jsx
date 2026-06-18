import { motion } from 'framer-motion'
import { Loader2, GitBranch, Combine, Wand2, CheckCircle2 } from 'lucide-react'

const PHASES = {
  routing:    { icon: <GitBranch className="w-4 h-4" />,     label: 'Generating Expert Routes',       color: '#8b5cf6' },
  inferring:  { icon: <Loader2  className="w-4 h-4 animate-spin" />, label: 'Running Parallel Inference', color: '#06b6d4' },
  generating: { icon: <Combine  className="w-4 h-4" />,      label: 'Aggregating Expert Outputs',     color: '#10b981' },
  streaming:  { icon: <Wand2    className="w-4 h-4" />,      label: 'Generating Final Response',      color: '#f59e0b' },
}

export default function LoadingAnimation({ state }) {
  const { phase, routes = [], completedRoutes = [], aggregation, text } = state || {}
  const phaseInfo = PHASES[phase] || PHASES.routing

  return (
    <div className="flex items-start gap-3 max-w-[92%]">
      {/* Avatar */}
      <div className="flex-none w-9 h-9 rounded-xl bg-gradient-to-br from-brand-600 to-accent-purple flex items-center justify-center shadow-glow-purple">
        <motion.div
          animate={{ scale: [1, 1.1, 1] }}
          transition={{ duration: 1.5, repeat: Infinity }}
        >
          🧠
        </motion.div>
      </div>

      <div className="flex-1 space-y-3">
        {/* Phase indicator */}
        <div className="card p-3 rounded-2xl rounded-tl-sm">
          <div className="flex items-center gap-2 mb-3">
            <div style={{ color: phaseInfo.color }}>{phaseInfo.icon}</div>
            <span className="text-sm font-semibold text-slate-200">{phaseInfo.label}</span>
            <div className="flex gap-1 ml-auto">
              {[0, 1, 2].map(i => (
                <motion.div
                  key={i}
                  className="w-1.5 h-1.5 rounded-full bg-brand-400"
                  animate={{ scale: [1, 1.5, 1], opacity: [0.4, 1, 0.4] }}
                  transition={{ duration: 0.8, delay: i * 0.2, repeat: Infinity }}
                />
              ))}
            </div>
          </div>

          {/* Route indicators */}
          {routes.length > 0 && (
            <div className="grid grid-cols-2 gap-2">
              {routes.map((route) => {
                const isComplete = completedRoutes?.some(r => r.route_id === route.route_id)
                const completedData = completedRoutes?.find(r => r.route_id === route.route_id)

                return (
                  <motion.div
                    key={route.route_id}
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className={`flex items-center gap-2 p-2 rounded-lg transition-all duration-500 ${
                      isComplete
                        ? 'bg-surface-600 border border-surface-400'
                        : 'bg-surface-700 border border-surface-600'
                    }`}
                  >
                    {/* Status dot */}
                    {isComplete ? (
                      <CheckCircle2 className="w-3.5 h-3.5 flex-none" style={{ color: route.color }} />
                    ) : (
                      <motion.div
                        className="w-3.5 h-3.5 rounded-full border-2 flex-none"
                        style={{ borderColor: route.color }}
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                      />
                    )}

                    <div className="flex-1 min-w-0">
                      <div className="text-[10px] font-bold truncate" style={{ color: route.color }}>
                        {route.name}
                      </div>
                      <div className="text-[9px] text-slate-500 truncate">
                        {isComplete
                          ? `${(completedData?.confidence * 100).toFixed(1)}% conf`
                          : route.description || 'Running...'}
                      </div>
                    </div>
                  </motion.div>
                )
              })}
            </div>
          )}

          {/* Aggregation result preview */}
          {aggregation && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              className="mt-3 pt-2 border-t border-surface-600"
            >
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <Combine className="w-3 h-3 text-accent-green" />
                <span>Winner: <strong style={{ color: aggregation.winner_route ? '#10b981' : '#8b5cf6' }}>
                  Route {aggregation.winner_route}
                </strong></span>
                <span className="text-slate-600">·</span>
                <span>{(aggregation.confidence * 100).toFixed(1)}% confidence</span>
              </div>
            </motion.div>
          )}

          {/* Streaming text */}
          {phase === 'streaming' && text && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="mt-3 pt-2 border-t border-surface-600"
            >
              <p className="text-sm text-slate-300 leading-relaxed typing-cursor">
                {text}
              </p>
            </motion.div>
          )}
        </div>

        {/* Progress flow visual */}
        {phase === 'inferring' && (
          <div className="flex items-center gap-1 px-3">
            {['Routing', 'Inference', 'Aggregation', 'Response'].map((step, i) => {
              const phaseIdx = { routing: 0, inferring: 1, generating: 2, streaming: 3 }[phase] || 0
              const active = i <= phaseIdx
              return (
                <div key={step} className="flex items-center gap-1 flex-1">
                  <div className={`flex-none w-2 h-2 rounded-full transition-all duration-500 ${
                    active ? 'bg-brand-400 shadow-glow-purple' : 'bg-surface-500'
                  }`} />
                  {i < 3 && (
                    <div className={`flex-1 h-px transition-all duration-500 ${
                      active ? 'bg-gradient-to-r from-brand-400 to-brand-400/20' : 'bg-surface-600'
                    }`} />
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}

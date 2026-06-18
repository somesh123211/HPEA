import { useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { GitBranch, Zap, CheckCircle, Clock, ArrowDown } from 'lucide-react'

const IDLE_ROUTES = [
  { route_id: 'A', name: 'Route Alpha',  color: '#6366f1', expert_ids: [0, 1], description: 'Language & World Knowledge' },
  { route_id: 'B', name: 'Route Beta',   color: '#06b6d4', expert_ids: [2, 3], description: 'Science & Mathematical Logic' },
  { route_id: 'C', name: 'Route Gamma',  color: '#10b981', expert_ids: [4, 5], description: 'Code & Deep Reasoning' },
  { route_id: 'D', name: 'Route Delta',  color: '#f59e0b', expert_ids: [6, 7], description: 'Astronomical & Cultural Context' },
]

const EXPERT_NAMES = {
  0: 'Language & Syntax', 1: 'World Knowledge',
  2: 'Science & Physics',  3: 'Math & Logic',
  4: 'Code & Engineering', 5: 'Reasoning',
  6: 'Astronomy & Space',  7: 'History & Culture',
}

export default function ExpertRouteVisualizer({ session }) {
  const routes = session?.routes || IDLE_ROUTES
  const completed = session?.completedRoutes || []
  const aggregation = session?.aggregation
  const phase = session?.phase || 'idle'
  const isActive = phase !== 'idle' && phase !== 'done'

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <GitBranch className="w-4 h-4 text-brand-400" />
          <span className="text-sm font-semibold text-slate-200">Expert Route Graph</span>
        </div>
        <StatusBadge phase={phase} />
      </div>

      {/* Architecture diagram */}
      <div className="card p-4 space-y-4">
        {/* Prompt Node */}
        <div className="flex justify-center">
          <div className="px-4 py-2 rounded-xl bg-brand-500/15 border border-brand-500/30 text-xs font-bold text-brand-300 flex items-center gap-1.5">
            <Zap className="w-3 h-3" />
            User Prompt
          </div>
        </div>

        {/* Routing controller */}
        <div className="flex justify-center">
          <div className="flex flex-col items-center gap-1">
            <div className="w-px h-4 bg-brand-500/30" />
            <div className="px-3 py-1.5 rounded-lg bg-surface-600 border border-surface-400 text-[10px] font-semibold text-slate-400">
              HPEA Routing Controller
            </div>
          </div>
        </div>

        {/* Fork lines */}
        <div className="flex justify-center">
          <div className="w-px h-3 bg-brand-500/30" />
        </div>

        {/* Routes grid */}
        <div className="grid grid-cols-2 gap-2">
          {routes.map((route, idx) => {
            const completedData = completed.find(c => c.route_id === route.route_id)
            const isComplete = !!completedData || phase === 'done'
            const weight = aggregation?.weights?.[route.route_id]

            return (
              <motion.div
                key={route.route_id}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: idx * 0.08 }}
                className={`relative rounded-xl border p-2.5 space-y-2 transition-all duration-500 ${
                  isComplete
                    ? 'border-opacity-50 bg-surface-700'
                    : 'border-surface-500 bg-surface-800'
                }`}
                style={{
                  borderColor: isComplete ? route.color + '60' : undefined,
                  boxShadow: isComplete ? `0 0 12px ${route.color}20` : undefined,
                }}
              >
                {/* Route header */}
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-black" style={{ color: route.color }}>
                    {route.name}
                  </span>
                  {isComplete ? (
                    <CheckCircle className="w-3 h-3" style={{ color: route.color }} />
                  ) : isActive ? (
                    <motion.div
                      className="w-2.5 h-2.5 rounded-full"
                      style={{ background: route.color }}
                      animate={{ scale: [1, 1.4, 1], opacity: [0.5, 1, 0.5] }}
                      transition={{ duration: 1, repeat: Infinity, delay: idx * 0.2 }}
                    />
                  ) : null}
                </div>

                {/* Expert chips */}
                <div className="flex flex-wrap gap-1">
                  {route.expert_ids?.map(eid => (
                    <span
                      key={eid}
                      className="text-[8px] px-1.5 py-0.5 rounded-full font-medium"
                      style={{
                        background: route.color + '20',
                        color: route.color,
                        border: `1px solid ${route.color}30`,
                      }}
                    >
                      {EXPERT_NAMES[eid]?.split(' ')[0]}
                    </span>
                  ))}
                </div>

                {/* Confidence bar */}
                {completedData?.confidence !== undefined && (
                  <div className="space-y-1">
                    <div className="flex justify-between text-[9px] text-slate-500">
                      <span>Confidence</span>
                      <span style={{ color: route.color }}>
                        {(completedData.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-1 bg-surface-600 rounded-full overflow-hidden">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${completedData.confidence * 100}%` }}
                        transition={{ duration: 0.8 }}
                        className="h-full rounded-full"
                        style={{ background: route.color }}
                      />
                    </div>
                  </div>
                )}

                {/* Weight badge */}
                {weight !== undefined && (
                  <div
                    className="text-[9px] font-bold text-center py-0.5 rounded-md"
                    style={{ background: route.color + '20', color: route.color }}
                  >
                    Weight: {(weight * 100).toFixed(1)}%
                  </div>
                )}

                {/* Active flow particle */}
                {isActive && !isComplete && (
                  <motion.div
                    className="absolute inset-x-0 top-0 h-0.5 rounded-t-xl overflow-hidden"
                    style={{ background: `linear-gradient(90deg, transparent, ${route.color}, transparent)` }}
                    animate={{ x: ['-100%', '100%'] }}
                    transition={{ duration: 1.5, repeat: Infinity, delay: idx * 0.3 }}
                  />
                )}
              </motion.div>
            )
          })}
        </div>

        {/* Aggregation node */}
        <div className="flex flex-col items-center gap-1 pt-1">
          <div className="w-px h-4 bg-gradient-to-b from-transparent to-accent-green/50" />
          <div className={`px-3 py-2 rounded-xl border text-[10px] font-semibold flex items-center gap-1.5 transition-all duration-500 ${
            aggregation
              ? 'bg-accent-green/10 border-accent-green/30 text-accent-green'
              : 'bg-surface-700 border-surface-500 text-slate-500'
          }`}>
            <ArrowDown className="w-3 h-3" />
            Expert Aggregation Engine
          </div>
        </div>

        {/* Winner badge */}
        <AnimatePresence>
          {aggregation?.winner_route && (
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              className="flex flex-col items-center gap-1"
            >
              <div className="w-px h-3 bg-accent-green/30" />
              <div className="px-4 py-2 rounded-xl bg-accent-amber/10 border border-accent-amber/30 text-xs font-bold text-accent-amber flex items-center gap-1.5">
                🏆 Route {aggregation.winner_route} Selected
                <span className="text-accent-amber/60 font-normal">
                  ({(aggregation.confidence * 100).toFixed(1)}%)
                </span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Legend */}
      <div className="space-y-1.5">
        <p className="section-label">Expert Domains</p>
        <div className="grid grid-cols-2 gap-1">
          {Object.entries(EXPERT_NAMES).map(([id, name]) => (
            <div key={id} className="flex items-center gap-1.5 text-[10px] text-slate-500">
              <div className="w-1.5 h-1.5 rounded-full bg-brand-400/50" />
              <span>E{id}: {name}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function StatusBadge({ phase }) {
  const badges = {
    idle:       { label: 'Ready',      cls: 'bg-surface-600 text-slate-400' },
    routing:    { label: 'Routing',    cls: 'bg-brand-500/20 text-brand-300 animate-pulse' },
    inferring:  { label: 'Inferring',  cls: 'bg-accent-cyan/20 text-accent-cyan animate-pulse' },
    generating: { label: 'Aggregating', cls: 'bg-accent-green/20 text-accent-green animate-pulse' },
    streaming:  { label: 'Streaming', cls: 'bg-accent-amber/20 text-accent-amber animate-pulse' },
    done:       { label: 'Complete',   cls: 'bg-accent-green/20 text-accent-green' },
  }
  const b = badges[phase] || badges.idle
  return (
    <span className={`badge ${b.cls} border border-current/20 text-[10px]`}>
      {b.label}
    </span>
  )
}

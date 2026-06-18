import { useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Activity, TrendingUp, Award } from 'lucide-react'

export default function ConfidenceDashboard({ session }) {
  const aggregation = session?.aggregation
  const routes = session?.routes || []
  const completed = session?.completedRoutes || []
  const phase = session?.phase || 'idle'

  const routeScores = aggregation?.route_scores || {}
  const routeWeights = aggregation?.route_weights || {}
  const tokenStats = aggregation?.token_level_stats || []

  const allRoutes = useMemo(() => {
    const base = routes.length > 0 ? routes : [
      { route_id: 'A', name: 'Route Alpha', color: '#6366f1' },
      { route_id: 'B', name: 'Route Beta',  color: '#06b6d4' },
      { route_id: 'C', name: 'Route Gamma', color: '#10b981' },
      { route_id: 'D', name: 'Route Delta', color: '#f59e0b' },
    ]
    return base.map(r => {
      const comp = completed.find(c => c.route_id === r.route_id)
      return {
        ...r,
        confidence: comp?.confidence ?? routeScores[r.route_id] ?? null,
        weight: routeWeights[r.route_id] ?? null,
        inference_ms: comp?.inference_time_ms ?? null,
      }
    })
  }, [routes, completed, routeScores, routeWeights])

  const winner = aggregation?.winner_route_id

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center gap-2">
        <Activity className="w-4 h-4 text-accent-cyan" />
        <span className="text-sm font-semibold text-slate-200">Confidence Dashboard</span>
      </div>

      {/* Overall confidence meter */}
      {aggregation?.aggregated_confidence != null && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="card p-4 space-y-3"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-400 font-medium">Aggregated System Confidence</span>
            <TrendingUp className="w-3.5 h-3.5 text-accent-green" />
          </div>

          <div className="relative">
            <div className="text-3xl font-black glow-text">
              {(aggregation.aggregated_confidence * 100).toFixed(1)}%
            </div>
            <div className="text-[10px] text-slate-500 mt-0.5">
              via {aggregation.method_used || 'weighted_vote'}
            </div>
          </div>

          {/* Radial-style bar */}
          <div className="h-2 bg-surface-600 rounded-full overflow-hidden">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${aggregation.aggregated_confidence * 100}%` }}
              transition={{ duration: 1, ease: 'easeOut' }}
              className="h-full rounded-full bg-gradient-to-r from-brand-500 to-accent-cyan"
            />
          </div>
        </motion.div>
      )}

      {/* Per-route confidence cards */}
      <div className="space-y-2">
        <p className="section-label">Route Confidence Scores</p>
        {allRoutes.map((route, idx) => (
          <RouteConfidenceCard
            key={route.route_id}
            route={route}
            isWinner={route.route_id === winner}
            delay={idx * 0.1}
          />
        ))}
      </div>

      {/* Idle state */}
      {phase === 'idle' && completed.length === 0 && (
        <div className="text-center py-8 space-y-2">
          <div className="text-2xl">📊</div>
          <p className="text-xs text-slate-500">
            Send a message to see live confidence scores<br />from all expert routes
          </p>
        </div>
      )}

      {/* Token-level breakdown */}
      {tokenStats.length > 0 && (
        <div className="card p-3 space-y-2">
          <p className="section-label">Token-Level Route Winners</p>
          <div className="flex flex-wrap gap-1">
            {tokenStats.slice(0, 40).map((t, i) => {
              const route = allRoutes.find(r => r.route_id === t.winner)
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, scale: 0 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: i * 0.01 }}
                  className="w-4 h-4 rounded-sm flex items-center justify-center text-[7px] font-black text-white"
                  style={{ background: route?.color || '#555' }}
                  title={`Token ${i}: Route ${t.winner}`}
                >
                  {t.winner}
                </motion.div>
              )
            })}
          </div>
          <p className="text-[9px] text-slate-600">Each cell = one token, colored by winning route</p>
        </div>
      )}

      {/* Aggregation method info */}
      <div className="card p-3 space-y-2">
        <p className="section-label">Aggregation Methods</p>
        {[
          { name: 'Weighted Vote',      desc: 'Routes weighted by confidence score' },
          { name: 'Prob. Averaging',    desc: 'Mean of softmax distributions' },
          { name: 'Majority Voting',    desc: 'Equal weight per-route vote' },
        ].map((m, i) => (
          <div key={m.name} className="flex items-start gap-2">
            <div className={`mt-0.5 w-2 h-2 rounded-full flex-none ${
              i === 0 ? 'bg-brand-400' : 'bg-surface-500'
            }`} />
            <div>
              <div className="text-[10px] font-semibold text-slate-300">{m.name}</div>
              <div className="text-[9px] text-slate-600">{m.desc}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function RouteConfidenceCard({ route, isWinner, delay }) {
  const conf = route.confidence
  const weight = route.weight
  const hasData = conf !== null

  return (
    <motion.div
      initial={{ opacity: 0, x: 10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay }}
      className={`card p-3 space-y-2 transition-all duration-500 ${
        isWinner ? 'border border-opacity-40' : ''
      }`}
      style={isWinner ? { borderColor: route.color + '50', boxShadow: `0 0 16px ${route.color}20` } : {}}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full" style={{ background: route.color }} />
          <span className="text-xs font-semibold" style={{ color: route.color }}>
            {route.name}
          </span>
          {isWinner && (
            <Award className="w-3 h-3 text-accent-amber" />
          )}
        </div>
        <span className="text-xs font-bold" style={{ color: route.color }}>
          {hasData ? `${(conf * 100).toFixed(1)}%` : '—'}
        </span>
      </div>

      {/* Confidence bar */}
      <div className="h-1.5 bg-surface-600 rounded-full overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: hasData ? `${conf * 100}%` : 0 }}
          transition={{ duration: 0.8, delay: delay + 0.2 }}
          className="h-full rounded-full"
          style={{ background: `linear-gradient(90deg, ${route.color}99, ${route.color})` }}
        />
      </div>

      {/* Stats row */}
      <div className="flex items-center justify-between text-[9px] text-slate-600">
        <span>Weight: {weight !== null ? `${(weight * 100).toFixed(1)}%` : '—'}</span>
        {route.inference_ms && (
          <span>{route.inference_ms.toFixed(0)}ms</span>
        )}
      </div>
    </motion.div>
  )
}

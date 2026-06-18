import { motion } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { User, Bot, Trophy, Clock, BarChart2 } from 'lucide-react'

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="flex items-start gap-3 max-w-[80%]">
          <div className="bg-gradient-to-br from-brand-500 to-accent-cyan rounded-2xl rounded-tr-sm px-4 py-3">
            <p className="text-white text-sm leading-relaxed">{message.content}</p>
          </div>
          <div className="flex-none w-8 h-8 rounded-xl bg-surface-600 flex items-center justify-center text-slate-400">
            <User className="w-4 h-4" />
          </div>
        </div>
      </div>
    )
  }

  // Assistant message
  return (
    <div className="flex items-start gap-3 max-w-[92%]">
      <div className="flex-none w-9 h-9 rounded-xl bg-gradient-to-br from-brand-600 to-accent-purple flex items-center justify-center shadow-glow-purple">
        <Bot className="w-4 h-4 text-white" />
      </div>

      <div className="flex-1 space-y-3">
        {/* Main response */}
        <div className="card p-4 rounded-2xl rounded-tl-sm">
          <div className="prose-hpea">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        </div>

        {/* Aggregation metadata */}
        {message.aggregation && (
          <AggregationMeta aggregation={message.aggregation} routes={message.routes} />
        )}
      </div>
    </div>
  )
}

function AggregationMeta({ aggregation, routes }) {
  const summary = aggregation?.summary
  if (!summary) return null

  const breakdown = summary.route_breakdown || []

  return (
    <motion.div
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      transition={{ delay: 0.2 }}
      className="card p-3 space-y-2.5"
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <BarChart2 className="w-3.5 h-3.5 text-brand-400" />
          <span className="text-xs font-semibold text-slate-300">HPEA Aggregation</span>
          <span className="badge bg-brand-500/15 text-brand-300 border-brand-500/20 text-[10px]">
            {summary.method}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <Trophy className="w-3 h-3 text-accent-amber" />
          <span className="text-xs font-bold text-accent-amber">
            Route {summary.winner} wins
          </span>
        </div>
      </div>

      {/* Route bars */}
      <div className="space-y-1.5">
        {breakdown.map((r) => {
          const route = routes?.find(rt => rt.route_id === r.route)
          const color = route?.color || '#8b5cf6'
          return (
            <div key={r.route} className="flex items-center gap-2">
              <span
                className="text-[10px] font-bold w-10 flex-none"
                style={{ color }}
              >
                {r.route}
              </span>
              <div className="flex-1 h-1.5 bg-surface-500 rounded-full overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${r.pct}%` }}
                  transition={{ duration: 0.8, delay: 0.3 + breakdown.indexOf(r) * 0.1 }}
                  className="h-full rounded-full"
                  style={{ background: color }}
                />
              </div>
              <span className="text-[10px] text-slate-500 w-10 text-right flex-none">
                {r.pct}%
              </span>
              <span className="text-[10px] text-slate-600 flex-none">
                {(r.score * 100).toFixed(0)}% conf
              </span>
            </div>
          )
        })}
      </div>

      {/* Summary stats */}
      <div className="flex items-center gap-3 pt-1 border-t border-surface-600">
        <StatChip
          label="Agg. Confidence"
          value={`${((aggregation?.aggregated_confidence || 0) * 100).toFixed(1)}%`}
          color="brand"
        />
        <StatChip
          label="Dominant Route"
          value={`${summary.dominant_route_pct}%`}
          color="amber"
        />
        <StatChip
          label="Winning Route"
          value={`Route ${summary.winner}`}
          color="green"
        />
      </div>
    </motion.div>
  )
}

function StatChip({ label, value, color }) {
  const colors = {
    brand: 'text-brand-300',
    amber: 'text-accent-amber',
    green: 'text-accent-green',
    cyan:  'text-accent-cyan',
  }
  return (
    <div className="flex flex-col">
      <span className="text-[9px] text-slate-600 uppercase tracking-wider">{label}</span>
      <span className={`text-xs font-bold ${colors[color]}`}>{value}</span>
    </div>
  )
}

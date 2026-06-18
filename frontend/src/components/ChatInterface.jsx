import { useState, useRef, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Sparkles, ChevronRight, Zap, RotateCcw } from 'lucide-react'
import MessageBubble from './MessageBubble'
import LoadingAnimation from './LoadingAnimation'

const EXAMPLE_PROMPTS = [
  { label: 'Science', text: 'Explain how photosynthesis works at the molecular level.' },
  { label: 'Code', text: 'Write Python code for Binary Search with explanation.' },
  { label: 'Astronomy', text: 'What causes solar eclipses and how are they predicted?' },
  { label: 'AI', text: 'Explain Machine Learning and its main categories.' },
  { label: 'Math', text: 'Explain the Fourier Transform and its applications.' },
  { label: 'History', text: 'What was the significance of the Industrial Revolution?' },
]

export default function ChatInterface({ apiBase, onSessionUpdate }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [streamState, setStreamState] = useState(null) // current streaming state
  const [error, setError] = useState(null)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)
  const abortRef = useRef(null)

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => { scrollToBottom() }, [messages, streamState])

  const handleSend = useCallback(async (promptText) => {
    const prompt = (promptText || input).trim()
    if (!prompt || isLoading) return

    setError(null)
    setInput('')
    setIsLoading(true)
    setStreamState({ phase: 'routing', routes: [], text: '' })

    const userMsg = { id: Date.now(), role: 'user', content: prompt }
    setMessages(prev => [...prev, userMsg])

    const controller = new AbortController()
    abortRef.current = controller

    try {
      const res = await fetch(`${apiBase}/generate/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt,
          use_adaptive_routing: true,
          aggregation_method: 'weighted_vote',
        }),
        signal: controller.signal,
      })

      if (!res.ok) throw new Error(`API Error: ${res.status}`)

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let sessionData = { routes: [], aggregation: null }
      let accumulatedText = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value, { stream: true })
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('event:')) {
            const eventType = line.slice(6).trim()
            const dataLine = lines[lines.indexOf(line) + 1]
            if (!dataLine?.startsWith('data:')) continue

            const data = JSON.parse(dataLine.slice(5).trim())

            switch (eventType) {
              case 'routes_ready':
                sessionData.routes = data.routes
                setStreamState(prev => ({ ...prev, phase: 'inferring', routes: data.routes }))
                onSessionUpdate?.({ phase: 'inferring', routes: data.routes })
                break

              case 'route_complete':
                setStreamState(prev => ({
                  ...prev,
                  completedRoutes: [...(prev.completedRoutes || []), data],
                }))
                onSessionUpdate?.(prev => ({
                  ...prev,
                  completedRoutes: [...((prev || {}).completedRoutes || []), data],
                }))
                break

              case 'aggregation_complete':
                sessionData.aggregation = data
                setStreamState(prev => ({ ...prev, phase: 'generating', aggregation: data }))
                onSessionUpdate?.(prev => ({ ...prev, phase: 'generating', aggregation: data }))
                break

              case 'token':
                accumulatedText += data.text
                setStreamState(prev => ({ ...prev, phase: 'streaming', text: accumulatedText }))
                break

              case 'done':
                const assistantMsg = {
                  id: Date.now() + 1,
                  role: 'assistant',
                  content: data.full_text,
                  aggregation: data.aggregation,
                  routes: sessionData.routes,
                }
                setMessages(prev => [...prev, assistantMsg])
                onSessionUpdate?.({
                  phase: 'done',
                  routes: sessionData.routes,
                  aggregation: data.aggregation,
                  routes_results: data.aggregation?.route_results,
                })
                setStreamState(null)
                break

              case 'error':
                throw new Error(data.message)
            }
          }
        }
      }
    } catch (err) {
      if (err.name !== 'AbortError') {
        setError(err.message || 'Something went wrong')
        setStreamState(null)
        // Fallback: try non-streaming
        try {
          const res = await fetch(`${apiBase}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt, use_adaptive_routing: true }),
          })
          if (res.ok) {
            const data = await res.json()
            setMessages(prev => [...prev, {
              id: Date.now() + 1,
              role: 'assistant',
              content: data.final_text,
              aggregation: data.aggregation,
              routes: data.routes,
            }])
            onSessionUpdate?.(data)
            setError(null)
          }
        } catch { /* silent */ }
      }
    } finally {
      setIsLoading(false)
      setStreamState(null)
      inputRef.current?.focus()
    }
  }, [input, isLoading, apiBase, onSessionUpdate])

  const handleStop = () => {
    abortRef.current?.abort()
    setIsLoading(false)
    setStreamState(null)
  }

  const handleClear = () => {
    setMessages([])
    onSessionUpdate?.(null)
    inputRef.current?.focus()
  }

  return (
    <div className="flex flex-col h-full">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6 space-y-6">
        <AnimatePresence mode="popLayout">
          {messages.length === 0 && !isLoading && (
            <motion.div
              key="welcome"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="flex flex-col items-center justify-center min-h-[60vh] text-center space-y-8"
            >
              {/* Hero */}
              <div className="space-y-4">
                <motion.div
                  animate={{ rotate: [0, 5, -5, 0] }}
                  transition={{ duration: 4, repeat: Infinity }}
                  className="text-6xl"
                >
                  🧠
                </motion.div>
                <h2 className="text-3xl sm:text-4xl font-black">
                  <span className="glow-text">Hyper-Parallel</span>
                  <br />
                  <span className="text-white">Expert Aggregation</span>
                </h2>
                <p className="text-slate-400 max-w-md text-sm leading-relaxed">
                  Multiple expert routing paths run in <strong className="text-brand-300">parallel</strong>,
                  their outputs combined through <strong className="text-accent-cyan">confidence-weighted voting</strong>
                  — producing superior AI responses without retraining.
                </p>
              </div>

              {/* Stats Row */}
              <div className="flex items-center gap-6">
                {[
                  { val: '4', label: 'Expert Routes', color: 'text-brand-300' },
                  { val: '∞', label: 'Parallel Paths', color: 'text-accent-cyan' },
                  { val: '3', label: 'Voting Methods', color: 'text-accent-green' },
                ].map(s => (
                  <div key={s.label} className="text-center">
                    <div className={`text-2xl font-black ${s.color}`}>{s.val}</div>
                    <div className="text-[11px] text-slate-500 font-medium">{s.label}</div>
                  </div>
                ))}
              </div>

              {/* Example Prompts */}
              <div className="w-full max-w-2xl">
                <p className="section-label text-center mb-3">Try an example</p>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                  {EXAMPLE_PROMPTS.map((ex) => (
                    <button
                      key={ex.label}
                      id={`example-${ex.label.toLowerCase()}`}
                      onClick={() => handleSend(ex.text)}
                      className="group p-3 rounded-xl glass card-hover text-left border border-surface-500 hover:border-brand-500/50 transition-all duration-200"
                    >
                      <div className="flex items-center gap-1.5 mb-1">
                        <span className="badge bg-brand-500/15 text-brand-300 border-brand-500/20">{ex.label}</span>
                      </div>
                      <p className="text-xs text-slate-400 group-hover:text-slate-300 line-clamp-2 leading-relaxed">
                        {ex.text}
                      </p>
                      <ChevronRight className="w-3 h-3 text-brand-400 opacity-0 group-hover:opacity-100 mt-1 transition-opacity" />
                    </button>
                  ))}
                </div>
              </div>
            </motion.div>
          )}

          {messages.map((msg, idx) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3, delay: 0.05 }}
            >
              <MessageBubble message={msg} />
            </motion.div>
          ))}

          {/* Streaming State */}
          {isLoading && streamState && (
            <motion.div
              key="streaming"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <LoadingAnimation state={streamState} />
            </motion.div>
          )}
        </AnimatePresence>

        {error && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex items-center gap-2 p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm"
          >
            <span>⚠️</span>
            <span>{error}</span>
          </motion.div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="flex-none p-4 sm:p-5 border-t border-surface-700 glass">
        {messages.length > 0 && (
          <div className="flex justify-end mb-2">
            <button
              id="clear-chat-btn"
              onClick={handleClear}
              className="btn-ghost text-xs py-1 px-2.5"
            >
              <RotateCcw className="w-3 h-3" />
              New Chat
            </button>
          </div>
        )}

        <div className="flex items-end gap-3">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              id="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  handleSend()
                }
              }}
              placeholder="Ask anything — HPEA runs 4 expert routes in parallel..."
              rows={1}
              className="input-dark resize-none max-h-36 overflow-y-auto pr-4"
              style={{ minHeight: '48px' }}
              onInput={(e) => {
                e.target.style.height = 'auto'
                e.target.style.height = Math.min(e.target.scrollHeight, 144) + 'px'
              }}
              disabled={isLoading}
            />
          </div>

          {isLoading ? (
            <button
              id="stop-btn"
              onClick={handleStop}
              className="flex-none w-12 h-12 rounded-xl bg-red-500/20 border border-red-500/30 text-red-400 hover:bg-red-500/30 transition-all flex items-center justify-center"
            >
              ■
            </button>
          ) : (
            <button
              id="send-btn"
              onClick={() => handleSend()}
              disabled={!input.trim()}
              className="btn-primary flex-none w-12 h-12 !px-0 justify-center"
            >
              <Send className="w-4 h-4" />
            </button>
          )}
        </div>

        <p className="text-[11px] text-slate-600 mt-2 flex items-center gap-1">
          <Zap className="w-3 h-3 text-accent-amber" />
          HPEA routes your query through 4 expert paths simultaneously — press Enter to send
        </p>
      </div>
    </div>
  )
}

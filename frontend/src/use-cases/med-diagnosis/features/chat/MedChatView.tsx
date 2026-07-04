import { useState, useRef, useEffect } from 'react'
import type { MedMode } from '../../types/chat'
import { useMedChat } from '../../hooks/useMedChat'
import { MODE_LABELS } from '../../config/app'
import { MED_SQL_SUGGESTIONS } from '../../config/app'
import MedAiTurnBody from './MedAiTurnBody'
import MedPipelinePanel from './MedPipelinePanel'

interface Props { mode: MedMode; onModeChange: (m: MedMode) => void }

const MODES: MedMode[] = ['basic', 'optimized', 'cypher', 'compare']

export default function MedChatView({ mode, onModeChange }: Props) {
  const { state, sendMessage, reset } = useMedChat()
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [state.turns, state.liveStages])

  const submit = (q: string) => {
    if (!q.trim() || state.streaming) return
    setInput('')
    sendMessage(q.trim(), mode)
  }

  return (
    <div className="flex h-full gap-4">
      {/* Chat column */}
      <div className="flex flex-col flex-1 min-w-0">
        {/* Mode selector */}
        <div className="flex gap-2 mb-4 flex-wrap">
          {MODES.map(m => (
            <button key={m} onClick={() => onModeChange(m)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors
                ${mode === m ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-300 hover:bg-gray-700'}`}>
              {m.charAt(0).toUpperCase() + m.slice(1)}
            </button>
          ))}
          <span className="text-xs text-gray-500 self-center ml-2">{MODE_LABELS[mode]}</span>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto space-y-4 pr-2">
          {state.turns.length === 0 && (
            <div className="space-y-3">
              <p className="text-gray-400 text-sm">Suggested questions:</p>
              <div className="flex flex-wrap gap-2">
                {MED_SQL_SUGGESTIONS.map((q, i) => (
                  <button key={i} onClick={() => submit(q)}
                    className="text-xs px-3 py-2 rounded-lg bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-700 transition-colors text-left">
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {state.turns.map((turn, i) => (
            <div key={i} className={`flex ${turn.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[85%] rounded-xl px-4 py-3
                ${turn.role === 'user'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-800 border border-gray-700 w-full'}`}>
                {turn.role === 'user'
                  ? <p>{turn.content}</p>
                  : <MedAiTurnBody turn={turn} onFollowUp={q => submit(q)} />
                }
              </div>
            </div>
          ))}

          {state.streaming && state.liveStages.length === 0 && (
            <div className="flex gap-1 px-4">
              {[0,1,2].map(i => (
                <div key={i} className="w-2 h-2 bg-blue-500 rounded-full animate-bounce"
                  style={{ animationDelay: `${i * 0.15}s` }} />
              ))}
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div className="mt-4 flex gap-2">
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && !e.shiftKey && submit(input)}
            placeholder="Ask about patients, diagnoses, lab results..."
            disabled={state.streaming}
            className="flex-1 bg-gray-800 border border-gray-600 rounded-xl px-4 py-3 text-sm
              text-gray-100 placeholder-gray-500 focus:outline-none focus:border-blue-500
              disabled:opacity-50 transition-colors"
          />
          <button onClick={() => submit(input)} disabled={state.streaming || !input.trim()}
            className="px-5 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 rounded-xl
              text-sm font-medium transition-colors">
            Send
          </button>
          <button onClick={reset} title="New session"
            className="px-3 py-3 bg-gray-700 hover:bg-gray-600 rounded-xl text-sm transition-colors">
            ↺
          </button>
        </div>
      </div>

      {/* Pipeline panel */}
      {(mode === 'optimized' || mode === 'cypher') && (
        <div className="w-64 shrink-0 bg-gray-800 border border-gray-700 rounded-xl p-4 h-fit sticky top-4">
          <MedPipelinePanel
            liveStages={state.liveStages}
            mode={mode}
            streaming={state.streaming}
          />
        </div>
      )}
    </div>
  )
}

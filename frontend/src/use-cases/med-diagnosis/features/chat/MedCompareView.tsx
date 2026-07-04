import { useState, useRef, useEffect } from 'react'
import { useMedChat } from '../../hooks/useMedChat'
import { MED_SQL_SUGGESTIONS } from '../../config/app'
import MedAiTurnBody from './MedAiTurnBody'
import MedPipelinePanel from './MedPipelinePanel'

export default function MedCompareView() {
  const basic = useMedChat('basic')
  const optimized = useMedChat('optimized')
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)
  const streaming = basic.state.streaming || optimized.state.streaming

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [basic.state.turns, optimized.state.turns])

  const submit = (q: string) => {
    if (!q.trim() || streaming) return
    setInput('')
    basic.sendMessage(q.trim(), 'basic')
    optimized.sendMessage(q.trim(), 'optimized')
  }

  const aiBasic = basic.state.turns.filter(t => t.role === 'assistant')
  const aiOpt   = optimized.state.turns.filter(t => t.role === 'assistant')
  const userTurns = basic.state.turns.filter(t => t.role === 'user')

  return (
    <div className="flex flex-col h-full">
      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="bg-gray-800 rounded-lg px-4 py-2 text-center">
          <span className="text-sm font-medium text-gray-300">Basic</span>
          <span className="ml-2 text-xs text-gray-500">naive vector RAG</span>
        </div>
        <div className="bg-blue-900/40 border border-blue-700 rounded-lg px-4 py-2 text-center">
          <span className="text-sm font-medium text-blue-300">Optimized</span>
          <span className="ml-2 text-xs text-blue-500">ContextOS 11-stage</span>
        </div>
      </div>

      {userTurns.length === 0 && (
        <div className="flex flex-wrap gap-2 mb-4">
          {MED_SQL_SUGGESTIONS.slice(0, 4).map((q, i) => (
            <button key={i} onClick={() => submit(q)}
              className="text-xs px-3 py-2 rounded-lg bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-700">
              {q}
            </button>
          ))}
        </div>
      )}

      <div className="flex-1 overflow-y-auto space-y-6">
        {userTurns.map((ut, i) => (
          <div key={i} className="space-y-3">
            <div className="flex justify-center">
              <div className="bg-blue-600 text-white rounded-xl px-4 py-2 text-sm max-w-lg text-center">
                {ut.content}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-gray-800 border border-gray-700 rounded-xl p-4">
                {aiBasic[i]
                  ? <MedAiTurnBody turn={aiBasic[i] as never} onFollowUp={submit} />
                  : <div className="flex gap-1">{[0,1,2].map(j => (
                      <div key={j} className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"
                        style={{ animationDelay: `${j * 0.15}s` }} />
                    ))}</div>
                }
              </div>
              <div className="bg-gray-800 border border-blue-800 rounded-xl p-4">
                {aiOpt[i]
                  ? <MedAiTurnBody turn={aiOpt[i] as never} onFollowUp={submit} />
                  : <div className="flex gap-1">{[0,1,2].map(j => (
                      <div key={j} className="w-2 h-2 bg-blue-500 rounded-full animate-bounce"
                        style={{ animationDelay: `${j * 0.15}s` }} />
                    ))}</div>
                }
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-gray-900 rounded-lg p-3">
                <MedPipelinePanel liveStages={basic.state.liveStages} mode="basic" streaming={basic.state.streaming} />
              </div>
              <div className="bg-gray-900 rounded-lg p-3">
                <MedPipelinePanel liveStages={optimized.state.liveStages} mode="optimized" streaming={optimized.state.streaming} />
              </div>
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      <div className="mt-4 flex gap-2">
        <input value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && submit(input)}
          placeholder="Ask a question to compare both modes..."
          disabled={streaming}
          className="flex-1 bg-gray-800 border border-gray-600 rounded-xl px-4 py-3 text-sm
            text-gray-100 placeholder-gray-500 focus:outline-none focus:border-blue-500 disabled:opacity-50" />
        <button onClick={() => submit(input)} disabled={streaming || !input.trim()}
          className="px-5 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 rounded-xl text-sm font-medium">
          Compare
        </button>
        <button onClick={() => { basic.reset(); optimized.reset() }}
          className="px-3 py-3 bg-gray-700 hover:bg-gray-600 rounded-xl text-sm">↺</button>
      </div>
    </div>
  )
}

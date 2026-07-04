import { useState, useCallback, useRef } from 'react'
import { postStream } from '../../../shared/api/client'
import type { Turn, AiTurn, LiveStage, MedMode, ChatState } from '../types/chat'

const LS_SESSION = 'ctxos.med.session_id'
const LS_TURNS   = 'ctxos.med.turns'

function loadSession(): string {
  return localStorage.getItem(LS_SESSION) ?? ''
}
function saveSession(id: string) {
  localStorage.setItem(LS_SESSION, id)
}
function loadTurns(): Turn[] {
  try { return JSON.parse(localStorage.getItem(LS_TURNS) ?? '[]') }
  catch { return [] }
}
function saveTurns(turns: Turn[]) {
  // Slim down platform payload before storing to avoid quota issues
  const slim = turns.map(t => {
    if (t.role !== 'assistant') return t
    const { platform, ...rest } = t as AiTurn
    return {
      ...rest,
      platform: platform ? {
        subgraph: platform.subgraph,
        pruning_diagnostics: platform.pruning_diagnostics,
        stage_meta: platform.stage_meta,
      } : undefined,
    }
  })
  try { localStorage.setItem(LS_TURNS, JSON.stringify(slim.slice(-20))) }
  catch { /* quota exceeded — skip */ }
}

export function useMedChat(fixedMode?: MedMode) {
  const [state, setState] = useState<ChatState>({
    turns: loadTurns(),
    liveStages: [],
    streaming: false,
    sessionId: loadSession(),
  })

  const sendMessage = useCallback(async (question: string, mode: MedMode) => {
    const effectiveMode = fixedMode ?? mode
    const sessionId = state.sessionId || crypto.randomUUID()
    saveSession(sessionId)

    const userTurn: Turn = { role: 'user', content: question }
    setState(s => ({ ...s, turns: [...s.turns, userTurn], liveStages: [], streaming: true, error: undefined }))

    const t0 = Date.now()
    let aiTurn: AiTurn = {
      role: 'assistant', answer_text: '', mode: effectiveMode, run_id: '',
    }

    try {
      for await (const { event, data } of postStream('/chat/stream', {
        question, mode: effectiveMode, session_id: sessionId, max_rows: 100,
      })) {
        const d = data as Record<string, unknown>
        if (event === 'stage') {
          setState(s => ({
            ...s,
            liveStages: [...s.liveStages, d as unknown as LiveStage],
          }))
        } else if (event === 'result') {
          aiTurn = {
            role: 'assistant',
            answer_text: d.answer_text as string ?? '',
            generated_sql: d.generated_sql as string,
            generated_cypher: d.generated_cypher as string,
            sql_error: d.sql_error as string,
            rows: d.rows as Record<string, unknown>[],
            follow_up_questions: d.follow_up_questions as string[],
            pattern: d.pattern as string,
            platform: d.platform as AiTurn['platform'],
            mode: effectiveMode,
            run_id: d.run_id as string ?? '',
            elapsed_ms: Date.now() - t0,
          }
        }
      }
    } catch (err: unknown) {
      aiTurn = {
        ...aiTurn,
        answer_text: `Error: ${err instanceof Error ? err.message : String(err)}`,
      }
    }

    setState(s => {
      const turns = [...s.turns, aiTurn]
      saveTurns(turns)
      return { ...s, turns, streaming: false, sessionId }
    })
  }, [state.sessionId, fixedMode])

  const reset = useCallback(() => {
    localStorage.removeItem(LS_TURNS)
    localStorage.removeItem(LS_SESSION)
    setState({ turns: [], liveStages: [], streaming: false, sessionId: '' })
  }, [])

  return { state, sendMessage, reset }
}

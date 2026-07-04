import type { LiveStage } from '../../types/chat'
import { stagesForMode } from '../../config/stages'

interface Props {
  liveStages: LiveStage[]
  mode: string
  streaming: boolean
}

const STAGE_ICONS: Record<string, string> = {
  question_received: '📥',
  question_rewritten: '✏️',
  metadata_fetched: '🔍',
  sql_generated: '🧠',
  sql_executed: '⚡',
  cypher_generated: '🧠',
  cypher_executed: '⚡',
  answer_synthesised: '💬',
}

export default function MedPipelinePanel({ liveStages, mode, streaming }: Props) {
  const defs = stagesForMode(mode)
  const completedIds = new Set(liveStages.map(s => s.name))

  return (
    <div className="space-y-1">
      <p className="text-xs text-gray-400 uppercase tracking-wider mb-2">Pipeline Stages</p>
      {defs.map(def => {
        const live = liveStages.find(s => s.name === def.id)
        const done = completedIds.has(def.id)
        const active = streaming && !done && defs[defs.findIndex(d => d.id === def.id) - 1]
          ? completedIds.has(defs[defs.findIndex(d => d.id === def.id) - 1].id)
          : false

        return (
          <div key={def.id}
            className={`flex items-center gap-2 px-3 py-1.5 rounded text-sm transition-all
              ${done ? 'bg-gray-800 text-gray-200' : 'text-gray-500'}
              ${active ? 'stage-enter' : ''}`}
          >
            <span className="w-5 text-center">
              {done ? (STAGE_ICONS[def.id] ?? '✓') : active ? '⏳' : '○'}
            </span>
            <span className="flex-1">{def.label}</span>
            {live?.elapsed_ms && (
              <span className="text-xs text-gray-500">{live.elapsed_ms}ms</span>
            )}
            {live?.chunks_selected != null && (
              <span className="text-xs text-blue-400">{live.chunks_selected} chunks</span>
            )}
            {live?.subgraph_nodes != null && (
              <span className="text-xs text-emerald-400">{live.subgraph_nodes} nodes</span>
            )}
            {live?.rows != null && (
              <span className="text-xs text-yellow-400">{live.rows} rows</span>
            )}
          </div>
        )
      })}
    </div>
  )
}

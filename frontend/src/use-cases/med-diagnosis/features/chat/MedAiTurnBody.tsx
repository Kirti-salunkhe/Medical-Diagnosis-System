import { useState } from 'react'
import type { AiTurn } from '../../types/chat'
import { MODE_COLORS } from '../../config/app'
import SqlTab from './tabs/SqlTab'
import RowsTab from './tabs/RowsTab'
import KgTab from './tabs/KgTab'
import LineageTab from './tabs/LineageTab'

const TABS = ['Chat', 'SQL', 'Rows', 'KG', 'Lineage'] as const
type Tab = typeof TABS[number]

interface Props {
  turn: AiTurn
  onFollowUp?: (q: string) => void
}

export default function MedAiTurnBody({ turn, onFollowUp }: Props) {
  const [tab, setTab] = useState<Tab>('Chat')
  const modeColor = MODE_COLORS[turn.mode] ?? 'bg-gray-600'
  const hasSql = !!turn.generated_sql
  const hasCypher = !!turn.generated_cypher
  const hasRows = (turn.rows?.length ?? 0) > 0
  const hasKg = (turn.platform?.subgraph?.nodes?.length ?? 0) > 0

  return (
    <div className="space-y-3">
      {/* Header badges */}
      <div className="flex flex-wrap gap-2 items-center">
        <span className={`text-xs px-2 py-0.5 rounded-full text-white ${modeColor}`}>
          {turn.mode}
        </span>
        {turn.pattern && (
          <span className="text-xs px-2 py-0.5 rounded-full bg-gray-700 text-gray-300">
            {turn.pattern}
          </span>
        )}
        {turn.elapsed_ms && (
          <span className="text-xs text-gray-500">{turn.elapsed_ms}ms</span>
        )}
        {turn.platform?.pruning_diagnostics?.chunks_selected != null && (
          <span className="text-xs text-blue-400">
            {turn.platform.pruning_diagnostics.chunks_selected} chunks
          </span>
        )}
        {hasKg && (
          <span className="text-xs text-emerald-400">
            {turn.platform?.subgraph?.nodes.length} nodes
          </span>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-gray-700">
        {TABS.map(t => {
          if (t === 'SQL' && !hasSql && !hasCypher) return null
          if (t === 'Rows' && !hasRows) return null
          if (t === 'KG' && !hasKg) return null
          return (
            <button key={t} onClick={() => setTab(t)}
              className={`px-3 py-1.5 text-sm transition-colors
                ${tab === t ? 'border-b-2 border-blue-500 text-white' : 'text-gray-400 hover:text-gray-200'}`}>
              {t}
              {t === 'Rows' && hasRows && (
                <span className="ml-1 text-xs text-yellow-400">({turn.rows!.length})</span>
              )}
            </button>
          )
        })}
      </div>

      {/* Tab content */}
      <div className="min-h-[60px]">
        {tab === 'Chat' && (
          <p className="text-gray-100 leading-relaxed whitespace-pre-wrap">{turn.answer_text}</p>
        )}
        {tab === 'SQL' && (
          <SqlTab sql={turn.generated_sql ?? turn.generated_cypher} error={turn.sql_error} />
        )}
        {tab === 'Rows' && <RowsTab rows={turn.rows} />}
        {tab === 'KG' && <KgTab platform={turn.platform} />}
        {tab === 'Lineage' && <LineageTab platform={turn.platform} />}
      </div>

      {/* Follow-up chips */}
      {(turn.follow_up_questions?.length ?? 0) > 0 && tab === 'Chat' && (
        <div className="flex flex-wrap gap-2 pt-1">
          {(turn.follow_up_questions ?? []).map((q, i) => (
            <button key={i} onClick={() => onFollowUp?.(q)}
              className="text-xs px-3 py-1.5 rounded-full bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-600 transition-colors">
              {q}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

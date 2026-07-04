export type MedMode = 'basic' | 'optimized' | 'cypher' | 'compare'

export interface SubgraphNode {
  id: string
  labels: string[]
  properties: Record<string, unknown>
}

export interface SubgraphRel {
  source: string
  target: string
  type: string
}

export interface Subgraph {
  nodes: SubgraphNode[]
  relationships: SubgraphRel[]
}

export interface PruningDiagnostics {
  tokens_used: number
  chunks_selected: number
  density: number
  target_met: boolean
}

export interface Platform {
  subgraph?: Subgraph
  stage_meta?: Record<string, unknown>
  pruning_diagnostics?: PruningDiagnostics
  bundle_text?: string
  bundle_chunks?: unknown[]
  intent?: { task_type: string; is_follow_up: boolean }
  query_rewritten?: string
}

export interface LiveStage {
  name: string
  elapsed_ms?: number
  chunks_selected?: number
  subgraph_nodes?: number
  pattern?: string
  rows?: number
  rewrite_used_history?: boolean
}

export interface AiTurn {
  role: 'assistant'
  answer_text: string
  generated_sql?: string
  generated_cypher?: string
  sql_error?: string
  rows?: Record<string, unknown>[]
  follow_up_questions?: string[]
  pattern?: string
  platform?: Platform
  mode: MedMode
  run_id: string
  elapsed_ms?: number
}

export interface UserTurn {
  role: 'user'
  content: string
}

export type Turn = UserTurn | AiTurn

export interface ChatState {
  turns: Turn[]
  liveStages: LiveStage[]
  streaming: boolean
  sessionId: string
  error?: string
}

export interface StageDefinition {
  id: string
  label: string
  onlyOptimized?: boolean
  onlySql?: boolean
  onlyCypher?: boolean
}

export const MED_STAGES: StageDefinition[] = [
  { id: 'question_received',  label: 'Receive question' },
  { id: 'question_rewritten', label: 'Rewrite using prior turns' },
  { id: 'metadata_fetched',   label: 'Fetch metadata + subgraph', onlyOptimized: true },
  { id: 'sql_generated',      label: 'LLM writes SQL',            onlySql: true },
  { id: 'sql_executed',       label: 'Execute against SQLite',    onlySql: true },
  { id: 'cypher_generated',   label: 'LLM writes Cypher',         onlyCypher: true },
  { id: 'cypher_executed',    label: 'Execute against Neo4j',     onlyCypher: true },
  { id: 'answer_synthesised', label: 'LLM synthesises answer' },
]

export function stagesForMode(mode: string): StageDefinition[] {
  return MED_STAGES.filter(s => {
    if (mode === 'cypher') return !s.onlySql
    if (mode === 'basic')  return !s.onlyOptimized && !s.onlyCypher
    return !s.onlyCypher
  })
}

import { useRef } from 'react'
import ForceGraph2D from 'react-force-graph-2d'

const NODE_COLORS: Record<string, string> = {
  Patient: '#3b82f6', Diagnosis: '#ef4444', LabResult: '#10b981',
  Medication: '#f59e0b', Symptom: '#8b5cf6', Provider: '#06b6d4',
  Encounter: '#64748b', Table: '#6366f1', Column: '#a3e635', BusinessTerm: '#fb923c',
}

interface SNode { id: string; labels: string[]; properties: Record<string, unknown> }
interface SRel  { source: string; target: string; type: string }
interface Props  { subgraph: { nodes: SNode[]; relationships: SRel[] }; height?: number }

function getColor(labels: string[]) {
  for (const l of labels) if (NODE_COLORS[l]) return NODE_COLORS[l]
  return '#94a3b8'
}
function getLabel(n: SNode) {
  const p = n.properties
  return String(p.tableName ?? p.columnName ?? p.term ?? p.drug_name ??
    p.test_name ?? p.icd10_code ?? p.patient_id ?? n.labels[0] ?? '').slice(0, 22)
}

export default function SubgraphView({ subgraph, height = 400 }: Props) {
  const ref = useRef<HTMLDivElement>(null)
  if (!subgraph.nodes.length)
    return <div className="flex items-center justify-center h-32 text-gray-500 text-sm">No subgraph data</div>

  const gd = {
    nodes: subgraph.nodes.map(n => ({ id: n.id, lbl: getLabel(n), col: getColor(n.labels) })),
    links: subgraph.relationships.map(r => ({ source: r.source, target: r.target, lbl: r.type })),
  }

  return (
    <div ref={ref} className="rounded-lg overflow-hidden bg-gray-900 border border-gray-700">
      <ForceGraph2D
        graphData={gd}
        width={ref.current?.clientWidth ?? 600}
        height={height}
        backgroundColor="#111827"
        nodeColor={(n: object) => (n as { col: string }).col}
        nodeLabel={(n: object) => (n as { lbl: string }).lbl}
        linkLabel={(l: object) => (l as { lbl: string }).lbl}
        linkColor={() => '#374151'}
        nodeRelSize={5}
        linkDirectionalArrowLength={4}
        linkDirectionalArrowRelPos={1}
        nodeCanvasObjectMode={() => 'after'}
        nodeCanvasObject={(node: object, ctx: CanvasRenderingContext2D, gs: number) => {
          const n = node as { lbl: string; x?: number; y?: number }
          if (!n.lbl || gs < 1.2) return
          ctx.font = `${10 / gs}px sans-serif`
          ctx.fillStyle = '#e2e8f0'
          ctx.textAlign = 'center'
          ctx.fillText(n.lbl, n.x ?? 0, (n.y ?? 0) + 10)
        }}
      />
    </div>
  )
}

import SubgraphView from '../kg/SubgraphView'
import type { Platform } from '../../../types/chat'

interface Props { platform?: Platform }

export default function KgTab({ platform }: Props) {
  const subgraph = platform?.subgraph
  if (!subgraph) return <p className="text-gray-500 text-sm">No subgraph data</p>
  return (
    <div className="space-y-2">
      <div className="flex gap-4 text-xs text-gray-400">
        <span>{subgraph.nodes.length} nodes</span>
        <span>{subgraph.relationships.length} relationships</span>
      </div>
      <SubgraphView subgraph={subgraph} height={380} />
    </div>
  )
}

import type { Platform } from '../../../types/chat'

interface Props { platform?: Platform }

export default function LineageTab({ platform }: Props) {
  const meta = platform?.stage_meta
  const pruning = platform?.pruning_diagnostics
  if (!meta && !pruning) return <p className="text-gray-500 text-sm">No pipeline diagnostics</p>

  return (
    <div className="space-y-3 text-xs">
      {pruning && (
        <div className="bg-gray-800 rounded p-3 space-y-1">
          <p className="text-gray-300 font-medium mb-2">Pruning Diagnostics</p>
          <div className="grid grid-cols-2 gap-1 text-gray-400">
            <span>Chunks selected:</span><span className="text-white">{pruning.chunks_selected}</span>
            <span>Tokens used:</span><span className="text-white">{pruning.tokens_used}</span>
            <span>Density:</span><span className="text-white">{pruning.density?.toFixed(3)}</span>
            <span>Target met:</span><span className={pruning.target_met ? 'text-green-400' : 'text-yellow-400'}>{String(pruning.target_met)}</span>
          </div>
        </div>
      )}
      {meta && Object.entries(meta).map(([stage, info]) => (
        <div key={stage} className="bg-gray-800 rounded p-3">
          <p className="text-gray-300 font-medium mb-1 capitalize">{stage.replace(/_/g, ' ')}</p>
          <pre className="text-gray-400 overflow-x-auto whitespace-pre-wrap">
            {JSON.stringify(info, null, 2)}
          </pre>
        </div>
      ))}
    </div>
  )
}

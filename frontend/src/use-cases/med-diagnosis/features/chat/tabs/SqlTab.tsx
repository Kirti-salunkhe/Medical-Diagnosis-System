interface Props {
  sql?: string
  error?: string
}

export default function SqlTab({ sql, error }: Props) {
  if (!sql) return <p className="text-gray-500 text-sm">No SQL generated</p>
  return (
    <div className="space-y-3">
      {error && (
        <div className="bg-red-900/40 border border-red-700 rounded p-2 text-red-300 text-xs">{error}</div>
      )}
      <pre className="bg-gray-900 border border-gray-700 rounded p-3 text-sm text-green-300 overflow-x-auto whitespace-pre-wrap">
        {sql}
      </pre>
    </div>
  )
}

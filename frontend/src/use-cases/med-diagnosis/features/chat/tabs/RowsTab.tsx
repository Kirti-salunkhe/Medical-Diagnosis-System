interface Props { rows?: Record<string, unknown>[] }

export default function RowsTab({ rows }: Props) {
  if (!rows?.length) return <p className="text-gray-500 text-sm">No rows returned</p>
  const cols = Object.keys(rows[0])
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs border-collapse">
        <thead>
          <tr className="bg-gray-800">
            {cols.map(c => (
              <th key={c} className="px-3 py-2 text-left text-gray-300 border-b border-gray-700 font-medium">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className={i % 2 === 0 ? 'bg-gray-900' : 'bg-gray-850'}>
              {cols.map(c => (
                <td key={c} className="px-3 py-1.5 text-gray-300 border-b border-gray-800">
                  {String(row[c] ?? '')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-xs text-gray-500 mt-2">{rows.length} row{rows.length !== 1 ? 's' : ''}</p>
    </div>
  )
}

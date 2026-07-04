import type { ReactNode } from 'react'
import type { MedMode } from '../types/chat'

interface Props {
  children: ReactNode
  mode: MedMode
}

export default function MedAppShell({ children, mode }: Props) {
  return (
    <div className="flex flex-col h-screen bg-gray-950">
      {/* Top bar */}
      <header className="flex items-center gap-3 px-6 py-3 bg-gray-900 border-b border-gray-800 shrink-0">
        <div className="flex items-center gap-2">
          <span className="text-xl">🏥</span>
          <span className="font-semibold text-white">Medical Diagnosis Assistant</span>
        </div>
        <span className="text-gray-600">|</span>
        <span className="text-sm text-gray-400">ContextOS Platform</span>
        <div className="ml-auto flex items-center gap-3">
          <span className={`text-xs px-2 py-1 rounded-full
            ${mode === 'optimized' ? 'bg-blue-900 text-blue-300' :
              mode === 'cypher' ? 'bg-purple-900 text-purple-300' :
              mode === 'compare' ? 'bg-emerald-900 text-emerald-300' :
              'bg-gray-700 text-gray-300'}`}>
            {mode}
          </span>
          <a href="/api/use-cases/med-diagnosis/health" target="_blank"
            className="text-xs text-gray-500 hover:text-gray-300 transition-colors">
            health ↗
          </a>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 overflow-hidden p-6">
        {children}
      </main>
    </div>
  )
}

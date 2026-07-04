import { useState } from 'react'
import type { MedMode } from './types/chat'
import MedAppShell from './layout/MedAppShell'
import MedChatView from './features/chat/MedChatView'
import MedCompareView from './features/chat/MedCompareView'

export default function ChatPage() {
  const [mode, setMode] = useState<MedMode>('optimized')
  return (
    <MedAppShell mode={mode}>
      {mode === 'compare'
        ? <MedCompareView />
        : <MedChatView mode={mode} onModeChange={setMode} />
      }
    </MedAppShell>
  )
}

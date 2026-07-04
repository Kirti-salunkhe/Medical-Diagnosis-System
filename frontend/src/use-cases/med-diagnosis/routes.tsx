import { Routes, Route, Navigate } from 'react-router-dom'
import ChatPage from './ChatPage'

export default function MedRoutes() {
  return (
    <Routes>
      <Route index element={<Navigate to="chat" replace />} />
      <Route path="chat" element={<ChatPage />} />
    </Routes>
  )
}

import { Routes, Route, Navigate } from 'react-router-dom'
import MedRoutes from './use-cases/med-diagnosis/routes'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/use-cases/med-diagnosis" replace />} />
      <Route path="/use-cases/med-diagnosis/*" element={<MedRoutes />} />
    </Routes>
  )
}

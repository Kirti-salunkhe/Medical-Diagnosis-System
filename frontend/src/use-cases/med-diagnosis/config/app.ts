import type { MedMode } from '../types/chat'

export const MODE_LABELS: Record<MedMode, string> = {
  basic: 'Basic — naive vector RAG',
  optimized: 'Optimized — ContextOS 11-stage',
  cypher: 'Cypher — text-to-Cypher',
  compare: 'Compare — Basic vs Optimized',
}

export const MODE_COLORS: Record<MedMode, string> = {
  basic: 'bg-gray-600',
  optimized: 'bg-blue-600',
  cypher: 'bg-purple-600',
  compare: 'bg-emerald-600',
}

export const MED_SQL_SUGGESTIONS = [
  'How many patients have Type 2 diabetes with HbA1c above 9%?',
  'List patients with abnormal creatinine in the last 30 days',
  'How many active prescriptions for metformin across all patients?',
  'Show diagnosis counts by ICD-10 code',
  'Which patients have both hypertension and chronic kidney disease?',
  'What is the average HbA1c for diabetic patients?',
  'Show all patients with critical lab results this year',
]

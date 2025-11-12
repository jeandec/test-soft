/**
 * Shared TypeScript types
 */

export interface ParquetFile {
  filename: string
  rows?: number
  columns?: number
  column_names?: string[]
  error?: string
}

export interface DataResponse {
  data: Record<string, any>[]
  columns: string[]
  total_rows: number
  page?: number
  page_size?: number
  total_pages?: number
}

export interface QueryRequest {
  query: string
  filename: string
}

export interface QueryResponse {
  success?: boolean
  data?: Record<string, any>[]
  columns?: string[]
  total_rows?: number
  limited?: boolean
  polars_code?: string
  tasks_executed?: TaskResult[]
  error?: string
  message?: string
  suggestion?: string
  generated_code?: string
  missing_columns?: string[]
}

export interface TaskResult {
  task_id: number
  type: string
  code: string
  success: boolean
  duration_ms: number
  result_rows?: number
  error?: string
}

export interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  polarsCode?: string
}

export type MessageRole = 'user' | 'assistant'

export interface ApiError {
  detail: string
}

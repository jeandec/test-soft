/**
 * Application configuration
 */

export const config = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  defaultPageSize: 50,
  maxVisibleColumns: 20,
} as const

export default config

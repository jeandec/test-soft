/**
 * Centralized API service for Parquet operations
 */

import axios, { AxiosError } from 'axios'
import config from '../config/config'
import type {
  ParquetFile,
  DataResponse,
  QueryRequest,
  QueryResponse,
  ApiError,
} from '../types'

const apiClient = axios.create({
  baseURL: config.apiBaseUrl,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

/**
 * List all available Parquet files
 */
export const listFiles = async (): Promise<ParquetFile[]> => {
  try {
    const response = await apiClient.get<ParquetFile[]>('/api/files')
    return response.data
  } catch (error) {
    console.error('Error loading files:', error)
    throw new Error(
      'Erreur lors du chargement des fichiers. Vérifiez que le backend est démarré sur ' +
        config.apiBaseUrl
    )
  }
}

/**
 * Get paginated data from a Parquet file
 */
export const getParquetData = async (
  filename: string,
  page: number = 0,
  pageSize: number = config.defaultPageSize,
  sortBy?: string,
  sortDesc: boolean = false
): Promise<DataResponse> => {
  const response = await apiClient.get<DataResponse>(`/api/data/${filename}`, {
    params: {
      page,
      page_size: pageSize,
      sort_by: sortBy,
      sort_desc: sortDesc,
    },
  })
  return response.data
}

/**
 * Execute a query on a Parquet file
 */
export const executeQuery = async (request: QueryRequest): Promise<QueryResponse> => {
  const response = await apiClient.post<QueryResponse>('/api/query', request)
  return response.data
}

/**
 * Extract error message from API error
 */
export const extractErrorMessage = (error: unknown): string => {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<ApiError>
    return axiosError.response?.data?.detail || axiosError.message || 'Erreur inconnue'
  }
  if (error instanceof Error) {
    return error.message
  }
  return 'Erreur inconnue'
}

export default {
  listFiles,
  getParquetData,
  executeQuery,
  extractErrorMessage,
}

/**
 * Custom hook for managing Parquet data
 */

import { useState, useEffect } from 'react'
import { getParquetData } from '../api/parquetApi'
import type { DataResponse } from '../types'

interface UseParquetDataOptions {
  filename: string
  page: number
  pageSize: number
  sortBy?: string
  sortDesc?: boolean
}

export const useParquetData = ({
  filename,
  page,
  pageSize,
  sortBy,
  sortDesc,
}: UseParquetDataOptions) => {
  const [data, setData] = useState<DataResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadData = async () => {
      setLoading(true)
      setError(null)

      try {
        const response = await getParquetData(filename, page, pageSize, sortBy, sortDesc)
        setData(response)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Erreur lors du chargement des données')
        console.error('Error loading data:', err)
      } finally {
        setLoading(false)
      }
    }

    loadData()
  }, [filename, page, pageSize, sortBy, sortDesc])

  return { data, loading, error }
}

export default useParquetData

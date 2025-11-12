import { useState, useEffect, useMemo } from 'react'
import {
  useReactTable,
  getCoreRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  flexRender,
  type ColumnDef,
  type SortingState,
} from '@tanstack/react-table'
import './DataTable.css'
import { useParquetData } from '../hooks/useParquetData'
import config from '../config/config'

interface DataTableProps {
  filename: string
  onLoadingChange: (loading: boolean) => void
}

function DataTable({ filename, onLoadingChange }: DataTableProps) {
  const [currentPage, setCurrentPage] = useState(0)
  const [sorting, setSorting] = useState<SortingState>([])
  const pageSize = config.defaultPageSize

  const sortBy = sorting.length > 0 ? sorting[0].id : undefined
  const sortDesc = sorting.length > 0 ? sorting[0].desc : false

  const { data: response, loading, error } = useParquetData({
    filename,
    page: currentPage,
    pageSize,
    sortBy,
    sortDesc,
  })

  useEffect(() => {
    onLoadingChange(loading)
  }, [loading, onLoadingChange])

  const tableColumns = useMemo<ColumnDef<any>[]>(() => {
    if (!response || response.columns.length === 0) return []

    return response.columns.map((col) => ({
      accessorKey: col,
      header: col,
      cell: (info: any) => {
        const value = info.getValue()
        return value !== null && value !== undefined ? String(value) : ''
      },
    }))
  }, [response?.columns])

  const table = useReactTable({
    data: response?.data || [],
    columns: tableColumns,
    getCoreRowModel: getCoreRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
    onSortingChange: setSorting,
    state: {
      sorting,
    },
    manualPagination: true,
    pageCount: response?.total_pages || 0,
  })

  if (error) {
    return (
      <div className="data-table-loading">
        <p style={{ color: '#ff6b6b' }}>{error}</p>
      </div>
    )
  }

  if (loading && !response) {
    return (
      <div className="data-table-loading">
        <p>Chargement des données...</p>
      </div>
    )
  }

  if (!response) {
    return null
  }

  return (
    <div className="data-table-container">
      <div className="data-table-header">
        <h2>{filename}</h2>
        <div className="data-table-info">
          {response.total_rows} lignes • {response.columns.length} colonnes
        </div>
      </div>

      <div className="data-table-wrapper">
        <table className="data-table">
          <thead>
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    onClick={
                      header.column.getCanSort()
                        ? header.column.getToggleSortingHandler()
                        : undefined
                    }
                    className={header.column.getCanSort() ? 'sortable' : ''}
                  >
                    <div>
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      {
                        {
                          asc: ' ↑',
                          desc: ' ↓',
                        }[header.column.getIsSorted() as string]
                      }
                    </div>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="data-table-pagination">
        <button
          onClick={() => setCurrentPage((prev) => Math.max(0, prev - 1))}
          disabled={currentPage === 0 || loading}
        >
          Précédent
        </button>
        <span>
          Page {currentPage + 1} sur {response.total_pages || 1}
        </span>
        <button
          onClick={() => setCurrentPage((prev) => prev + 1)}
          disabled={currentPage >= (response.total_pages || 1) - 1 || loading}
        >
          Suivant
        </button>
      </div>
    </div>
  )
}

export default DataTable

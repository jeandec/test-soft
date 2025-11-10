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
import axios from 'axios'
import './DataTable.css'

const API_BASE_URL = 'http://localhost:8000'

interface DataTableProps {
  filename: string
  onLoadingChange: (loading: boolean) => void
}

function DataTable({ filename, onLoadingChange }: DataTableProps) {
  const [data, setData] = useState<any[]>([])
  const [columns, setColumns] = useState<string[]>([])
  const [totalRows, setTotalRows] = useState(0)
  const [totalPages, setTotalPages] = useState(0)
  const [currentPage, setCurrentPage] = useState(0)
  const [pageSize] = useState(50)
  const [sorting, setSorting] = useState<SortingState>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadData()
  }, [filename, currentPage, sorting])

  useEffect(() => {
    onLoadingChange(loading)
  }, [loading, onLoadingChange])

  const loadData = async () => {
    setLoading(true)
    try {
      const sortBy = sorting.length > 0 ? sorting[0].id : undefined
      const sortDesc = sorting.length > 0 ? sorting[0].desc : false

      const response = await axios.get(`${API_BASE_URL}/api/data/${filename}`, {
        params: {
          page: currentPage,
          page_size: pageSize,
          sort_by: sortBy,
          sort_desc: sortDesc,
        },
      })

      setData(response.data.data)
      setColumns(response.data.columns)
      setTotalRows(response.data.total_rows)
      setTotalPages(response.data.total_pages)
    } catch (error) {
      console.error('Erreur lors du chargement des données:', error)
    } finally {
      setLoading(false)
    }
  }

  const tableColumns = useMemo<ColumnDef<any>[]>(() => {
    if (columns.length === 0) return []

    return columns.map((col) => ({
      accessorKey: col,
      header: col,
      cell: (info: any) => {
        const value = info.getValue()
        return value !== null && value !== undefined ? String(value) : ''
      },
    }))
  }, [columns])

  const table = useReactTable({
    data,
    columns: tableColumns,
    getCoreRowModel: getCoreRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
    onSortingChange: setSorting,
    state: {
      sorting,
    },
    manualPagination: true,
    pageCount: totalPages,
  })

  if (loading && data.length === 0) {
    return (
      <div className="data-table-loading">
        <p>Chargement des données...</p>
      </div>
    )
  }

  return (
    <div className="data-table-container">
      <div className="data-table-header">
        <h2>{filename}</h2>
        <div className="data-table-info">
          {totalRows} lignes • {columns.length} colonnes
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
                    onClick={header.column.getCanSort() ? header.column.getToggleSortingHandler() : undefined}
                    className={header.column.getCanSort() ? 'sortable' : ''}
                  >
                    <div>
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      {{
                        asc: ' ↑',
                        desc: ' ↓',
                      }[header.column.getIsSorted() as string] ?? ''}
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
          Page {currentPage + 1} sur {totalPages || 1}
        </span>
        <button
          onClick={() => setCurrentPage((prev) => prev + 1)}
          disabled={currentPage >= totalPages - 1 || loading}
        >
          Suivant
        </button>
      </div>
    </div>
  )
}

export default DataTable


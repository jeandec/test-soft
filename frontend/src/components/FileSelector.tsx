import { useState } from 'react'
import './FileSelector.css'

interface ParquetFile {
  filename: string
  rows: number
  columns: number
  column_names: string[]
}

interface FileSelectorProps {
  files: ParquetFile[]
  selectedFile: string | null
  onFileSelect: (filename: string) => void
  loading: boolean
}

function FileSelector({ files, selectedFile, onFileSelect, loading }: FileSelectorProps) {
  const [isOpen, setIsOpen] = useState(false)

  return (
    <div className="file-selector">
      <button 
        className="file-selector-button"
        onClick={() => setIsOpen(!isOpen)}
        disabled={loading}
      >
        {selectedFile ? selectedFile : 'Sélectionner un fichier'}
        <span className="arrow">{isOpen ? '▲' : '▼'}</span>
      </button>
      
      {isOpen && (
        <div className="file-selector-dropdown">
          {files.length === 0 ? (
            <div className="file-selector-item">Aucun fichier disponible</div>
          ) : (
            files.map((file) => (
              <div
                key={file.filename}
                className={`file-selector-item ${
                  selectedFile === file.filename ? 'selected' : ''
                }`}
                onClick={() => {
                  onFileSelect(file.filename)
                  setIsOpen(false)
                }}
              >
                <div className="file-name">{file.filename}</div>
                <div className="file-info">
                  {file.rows} lignes • {file.columns} colonnes
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}

export default FileSelector


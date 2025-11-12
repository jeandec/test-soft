import { useState, useEffect } from 'react'
import './App.css'
import FileSelector from './components/FileSelector'
import DataTable from './components/DataTable'
import Chat from './components/Chat'
import { listFiles } from './api/parquetApi'
import type { ParquetFile } from './types'

function App() {
  const [selectedFile, setSelectedFile] = useState<string | null>(null)
  const [files, setFiles] = useState<ParquetFile[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    // Load file list on startup
    loadFiles()
  }, [])

  const loadFiles = async () => {
    try {
      const fileList = await listFiles()
      setFiles(fileList)
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Erreur inconnue'
      alert(message)
    }
  }

  const handleFileSelect = (filename: string) => {
    setSelectedFile(filename)
  }

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>Parquet Viewer</h1>
        <FileSelector
          files={files}
          selectedFile={selectedFile}
          onFileSelect={handleFileSelect}
          loading={loading}
        />
      </header>

      <div className="app-content">
        <main className="table-container">
          {selectedFile ? (
            <DataTable filename={selectedFile} onLoadingChange={setLoading} />
          ) : (
            <div className="empty-state">
              <p>Sélectionnez un fichier Parquet pour commencer</p>
              {files.length > 0 && (
                <p style={{ fontSize: '0.9rem', color: '#888', marginTop: '0.5rem' }}>
                  {files.length} fichier(s) disponible(s)
                </p>
              )}
            </div>
          )}
        </main>

        <aside className="chat-container">
          <Chat currentFile={selectedFile} />
        </aside>
      </div>
    </div>
  )
}

export default App

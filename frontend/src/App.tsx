import { useState, useEffect } from 'react'
import './App.css'
import FileSelector from './components/FileSelector'
import DataTable from './components/DataTable'
import Chat from './components/Chat'
import axios from 'axios'

const API_BASE_URL = 'http://localhost:8000'

interface ParquetFile {
  filename: string
  rows: number
  columns: number
  column_names: string[]
}

function App() {
  const [selectedFile, setSelectedFile] = useState<string | null>(null)
  const [files, setFiles] = useState<ParquetFile[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    // Charger la liste des fichiers au démarrage
    loadFiles()
  }, [])

  const loadFiles = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/files`)
      setFiles(response.data)
    } catch (error) {
      console.error('Erreur lors du chargement des fichiers:', error)
      // Afficher un message d'erreur visible
      alert('Erreur lors du chargement des fichiers. Vérifiez que le backend est démarré sur http://localhost:8000')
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
            <DataTable 
              filename={selectedFile}
              onLoadingChange={setLoading}
            />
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

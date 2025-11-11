import { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import './Chat.css'

const API_BASE_URL = 'http://localhost:8000'

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  polarsCode?: string
}

interface ChatProps {
  currentFile?: string | null
}

function Chat({ currentFile }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 1,
      role: 'assistant',
      content: 'Bonjour ! Je suis votre assistant. Comment puis-je vous aider avec vos données Parquet ?',
      timestamp: new Date(),
    },
  ])
  const [inputValue, setInputValue] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async () => {
    if (!inputValue.trim() || isLoading) return

    // Vérifier qu'un fichier est sélectionné
    if (!currentFile) {
      const errorMessage: Message = {
        id: messages.length + 1,
        role: 'assistant',
        content: '❌ Veuillez d\'abord sélectionner un fichier Parquet pour pouvoir exécuter des requêtes.',
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, errorMessage])
      return
    }

    const userMessage: Message = {
      id: messages.length + 1,
      role: 'user',
      content: inputValue,
      timestamp: new Date(),
    }

    setMessages((prev) => [...prev, userMessage])
    const queryText = inputValue
    setInputValue('')
    setIsLoading(true)

    try {
      const response = await axios.post(`${API_BASE_URL}/api/query`, {
        query: queryText,
        filename: currentFile
      })

      if (response.data.error) {
        // Gérer les différents types d'erreurs
        let errorContent = ''
        const errorType = response.data.error
        
        if (errorType === 'query_refused') {
          errorContent = `🚫 Requête refusée\n\n${response.data.message}`
          if (response.data.suggestion) {
            errorContent += `\n\n💡 ${response.data.suggestion}`
          }
        } else if (errorType === 'missing_columns') {
          errorContent = `❌ Colonnes inexistantes\n\n${response.data.message}`
          if (response.data.suggestion) {
            errorContent += `\n\n💡 ${response.data.suggestion}`
          }
          if (response.data.generated_code) {
            errorContent += `\n\nCode généré :\n\`\`\`python\n${response.data.generated_code}\n\`\`\``
          }
        } else {
          errorContent = `❌ ${response.data.message}`
          if (response.data.suggestion) {
            errorContent += `\n\n💡 ${response.data.suggestion}`
          }
          if (response.data.generated_code) {
            errorContent += `\n\nCode généré :\n\`\`\`python\n${response.data.generated_code}\n\`\`\``
          }
        }

        const errorMessage: Message = {
          id: messages.length + 2,
          role: 'assistant',
          content: errorContent,
          timestamp: new Date(),
          polarsCode: response.data.generated_code
        }
        setMessages((prev) => [...prev, errorMessage])
      } else if (response.data.success) {
        // Détecter si c'est un résultat de comptage (1 ligne, 1 colonne "count")
        const isCountResult = response.data.total_rows === 1 && 
                              response.data.columns.length === 1 && 
                              response.data.columns[0] === 'count' &&
                              response.data.data.length > 0 &&
                              response.data.data[0].hasOwnProperty('count')
        
        let resultContent = ''
        if (isCountResult) {
          // Afficher la valeur du count
          const countValue = response.data.data[0].count
          resultContent = `✅ Résultat : ${countValue} ligne(s)\n\n`
        } else {
          // Afficher le nombre de lignes normalement
          const limitedText = response.data.limited ? ' (limité à 1000 lignes)' : ''
          resultContent = `✅ Résultat : ${response.data.total_rows} ligne(s)${limitedText}\n\n`
        }
        
        resultContent += `Code Polars généré :\n\`\`\`python\n${response.data.polars_code}\n\`\`\`\n\n`
        resultContent += `Colonnes : ${response.data.columns.join(', ')}`

        const successMessage: Message = {
          id: messages.length + 2,
          role: 'assistant',
          content: resultContent,
          timestamp: new Date(),
          polarsCode: response.data.polars_code
        }
        setMessages((prev) => [...prev, successMessage])
      }
    } catch (error: any) {
      const errorMessage: Message = {
        id: messages.length + 2,
        role: 'assistant',
        content: `❌ Erreur : ${error.response?.data?.detail || error.message || 'Erreur inconnue'}`,
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h3>Assistant</h3>
      </div>
      
      <div className="chat-messages">
        {messages.map((message) => (
          <div
            key={message.id}
            className={`chat-message ${message.role === 'user' ? 'user' : 'assistant'}`}
          >
            <div className="message-content">
              {message.content.split('\n').map((line, idx) => {
                // Détecter et formater les blocs de code
                if (line.trim().startsWith('```python')) {
                  return null // On gère le bloc via polarsCode
                }
                if (line.trim() === '```') {
                  return null
                }
                return <div key={idx}>{line || '\u00A0'}</div>
              })}
              {/* Afficher le bloc de code Polars si présent */}
              {message.polarsCode && (
                <div style={{ marginTop: '0.5rem' }}>
                  <div style={{ 
                    fontSize: '0.75rem', 
                    color: '#888', 
                    marginBottom: '0.25rem' 
                  }}>
                    Code Polars :
                  </div>
                  <pre style={{ 
                    background: 'rgba(0,0,0,0.3)', 
                    padding: '0.75rem', 
                    borderRadius: '4px',
                    fontSize: '0.85rem',
                    overflowX: 'auto',
                    margin: 0,
                    whiteSpace: 'pre-wrap',
                    wordBreak: 'break-word',
                    border: '1px solid rgba(255,255,255,0.1)'
                  }}>
                    <code>{message.polarsCode}</code>
                  </pre>
                </div>
              )}
            </div>
            <div className="message-time">
              {message.timestamp.toLocaleTimeString([], {
                hour: '2-digit',
                minute: '2-digit',
              })}
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="chat-message assistant">
            <div className="message-content">
              <span className="typing-indicator">●</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-container">
        <textarea
          className="chat-input"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Tapez votre message..."
          rows={3}
          disabled={isLoading}
        />
        <button
          className="chat-send-button"
          onClick={handleSend}
          disabled={!inputValue.trim() || isLoading}
        >
          Envoyer
        </button>
      </div>
    </div>
  )
}

export default Chat


import { useState, useRef, useEffect } from 'react'
import './Chat.css'
import { executeQuery, extractErrorMessage } from '../api/parquetApi'
import { formatQueryError, formatQuerySuccess } from '../utils/messageFormatter'
import type { Message } from '../types'

interface ChatProps {
  currentFile?: string | null
}

function Chat({ currentFile }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 1,
      role: 'assistant',
      content:
        'Bonjour ! Je suis votre assistant. Comment puis-je vous aider avec vos données Parquet ?',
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

    // Check that a file is selected
    if (!currentFile) {
      const errorMessage: Message = {
        id: messages.length + 1,
        role: 'assistant',
        content:
          "❌ Veuillez d'abord sélectionner un fichier Parquet pour pouvoir exécuter des requêtes.",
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
      const response = await executeQuery({
        query: queryText,
        filename: currentFile,
      })

      let responseContent: string
      let polarsCode: string | undefined

      if (response.error) {
        responseContent = formatQueryError(response)
        polarsCode = response.generated_code
      } else if (response.success) {
        responseContent = formatQuerySuccess(response)
        polarsCode = response.polars_code
      } else {
        responseContent = '❌ Erreur inattendue'
      }

      const assistantMessage: Message = {
        id: messages.length + 2,
        role: 'assistant',
        content: responseContent,
        timestamp: new Date(),
        polarsCode: polarsCode,
      }
      setMessages((prev) => [...prev, assistantMessage])
    } catch (error: any) {
      const errorMessage: Message = {
        id: messages.length + 2,
        role: 'assistant',
        content: `❌ Erreur : ${extractErrorMessage(error)}`,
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
                // Detect and format code blocks
                if (line.trim().startsWith('```python')) {
                  return null // Handle block via polarsCode
                }
                if (line.trim() === '```') {
                  return null
                }
                return <div key={idx}>{line || '\u00A0'}</div>
              })}
              {/* Display Polars code block if present */}
              {message.polarsCode && (
                <div style={{ marginTop: '0.5rem' }}>
                  <div
                    style={{
                      fontSize: '0.75rem',
                      color: '#888',
                      marginBottom: '0.25rem',
                    }}
                  >
                    Code Polars :
                  </div>
                  <pre
                    style={{
                      background: 'rgba(0,0,0,0.3)',
                      padding: '0.75rem',
                      borderRadius: '4px',
                      fontSize: '0.85rem',
                      overflowX: 'auto',
                      margin: 0,
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word',
                      border: '1px solid rgba(255,255,255,0.1)',
                    }}
                  >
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

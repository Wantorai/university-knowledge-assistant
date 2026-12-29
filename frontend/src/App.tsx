
import { useEffect, useRef, useState } from 'react'
import {
  getDocuments,
  uploadDocument,
  deleteDocument,
  askQuestion,
  type Document,
  type AskResponse,
} from './api'
import './App.css'

interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  sources?: AskResponse['sources']
}

function App() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loadingDocuments, setLoadingDocuments] = useState(true)
  const [documentsError, setDocumentsError] = useState<string | null>(null)

  const fileInputRef = useRef<HTMLInputElement>(null)

  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)

  const [deletingDocumentId, setDeletingDocumentId] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [asking, setAsking] = useState(false)
  const [selectedDocumentIds, setSelectedDocumentIds] = useState<string[]>([])

  useEffect(() => {
    async function loadDocuments() {
      try {
        const data = await getDocuments()
        setDocuments(data)
      } catch (error) {
        setDocumentsError(
          error instanceof Error ? error.message : 'Failed to load documents'
        )
      } finally {
        setLoadingDocuments(false)
      }
    }

    loadDocuments()
  }, [])

  useEffect(() => {
    const hasPendingDocuments = documents.some(
      (document) =>
        document.status === 'uploaded' ||
        document.status === 'processing'
    )

    if (!hasPendingDocuments) return

    const intervalId = window.setInterval(async () => {
      try {
        const updatedDocuments = await getDocuments()
        setDocuments(updatedDocuments)
      } catch (error) {
        console.error('Failed to refresh documents:', error)
      }
    }, 9000)

    return () => window.clearInterval(intervalId)
  }, [documents])

  async function handleFileUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]

    if (!file) return

    setUploading(true)
    setUploadError(null)

    try {
      await uploadDocument(file)

      const updatedDocuments = await getDocuments()
      setDocuments(updatedDocuments)
    } catch (error) {
      setUploadError(
        error instanceof Error ? error.message : 'Upload failed'
      )
    } finally {
      setUploading(false)
      event.target.value = ''
    }
  }

  async function handleDeleteDocument(documentId: string) {
    const confirmed = window.confirm(
      'Are you sure you want to delete this document?'
    )

    if (!confirmed) return

    setDeletingDocumentId(documentId)
    setDeleteError(null)

    try {
      await deleteDocument(documentId)

      setDocuments((currentDocuments) =>
        currentDocuments.filter((document) => document.id !== documentId)
      )

      setSelectedDocumentIds((current) =>
        current.filter((id) => id !== documentId)
      )

    } catch (error) {
      setDeleteError(
        error instanceof Error ? error.message : 'Failed to delete document'
      )
    } finally {
      setDeletingDocumentId(null)
    }
  }

  async function handleAskQuestion(questionText: string) {
    const trimmedQuestion = questionText.trim()

    if (!trimmedQuestion || asking) return

    setMessages((currentMessages) => [
      ...currentMessages,
      {
        role: 'user',
        content: trimmedQuestion,
      },
    ])

    setQuestion('')
    setAsking(true)

    try {
      const response = await askQuestion(
        trimmedQuestion,
        5,
        selectedDocumentIds
      )

      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: 'assistant',
          content: response.answer,
          sources: response.sources,
        },
      ])
    } catch (error) {
      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: 'assistant',
          content:
            error instanceof Error
              ? `Error: ${error.message}`
              : 'Failed to get an answer.',
        },
      ])
    } finally {
      setAsking(false)
    }
  }


  const toggleDocumentSelection = (documentId: string) => {
    setSelectedDocumentIds((current) =>
      current.includes(documentId)
        ? current.filter((id) => id !== documentId)
        : [...current, documentId]
    )
  }



  function handleQuestionKeyDown(
    event: React.KeyboardEvent<HTMLTextAreaElement>
  ) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleAskQuestion(question)
    }
  }

  function handleNewChat() {
    if (asking) return

    setMessages([])
    setQuestion('')
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">U</div>
          <div>
            <h1>Knowledge AI</h1>
            <span>Knowledge Assistant</span>
          </div>
        </div>

        <button className="new-chat" onClick={handleNewChat}>
          + New chat
        </button>

        <div className="sidebar-section">
          <div className="section-heading">
            <span>YOUR DOCUMENTS</span>
            <button
              title="Upload document"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
            >
              +
            </button>

            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx"
              hidden
              onChange={handleFileUpload}
            />
          </div>

          <div className="document-filter">
            <span>
              {selectedDocumentIds.length === 0
                ? 'All documents'
                : `Selected: ${selectedDocumentIds.length}`}
            </span>

            {selectedDocumentIds.length > 0 && (
              <button
                type="button"
                onClick={() => setSelectedDocumentIds([])}
                title="Show all documents"
              >
                ×
              </button>
            )}
          </div>

          {uploadError && (
            <div className="upload-error">
              {uploadError}
            </div>
          )}

          {deleteError && (
            <div className="upload-error">
              {deleteError}
            </div>
          )}

          {loadingDocuments ? (
            <div className="document-placeholder">
              <div>
                <strong>Loading documents...</strong>
              </div>
            </div>
          ) : documentsError ? (
            <div className="document-placeholder">
              <div>
                <strong>Failed to load documents</strong>
                <span>{documentsError}</span>
              </div>
            </div>
          ) : documents.length === 0 ? (
            <div className="document-placeholder">
              <div className="file-icon">PDF</div>
              <div>
                <strong>No documents yet</strong>
                <span>Upload PDF or DOCX files</span>
              </div>
            </div>
          ) : (
            <div className="documents-list">
              {documents.map((document) => (
                <div className="document-placeholder" key={document.id}>
                  <div className="file-icon">
                    {document.file_type.toUpperCase()}
                  </div>

                  <div className="document-info">
                    <button
                      className={`select-document ${
                        selectedDocumentIds.includes(document.id) ? 'selected' : ''
                      }`}
                      type="button"
                      onClick={() => toggleDocumentSelection(document.id)}
                      disabled={document.status !== 'processed'}
                    >
                      {document.filename}
                    </button>
                    <span>
                      {selectedDocumentIds.includes(document.id)
                        ? 'Selected'
                        : document.status}
                    </span>
                  </div>

                  <button
                    className="delete-document"
                    title="Delete document"
                    onClick={() => handleDeleteDocument(document.id)}
                    disabled={
                      deletingDocumentId === document.id ||
                      document.status === 'processing'
                    }
                  >
                    {deletingDocumentId === document.id ? '...' : '×'}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="sidebar-footer">
          <span className="status-dot" />
          Backend connection will be added
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <span>
            Workspace / <strong>New conversation</strong>
          </span>

          <div className="model-label">
            <span className="status-dot" />
            AI Assistant
          </div>
        </header>

        <section className="chat">

          <div className="search-scope">
            Searching in:{' '}
            <strong>
              {selectedDocumentIds.length === 0
                ? 'All documents'
                : documents
                    .filter((document) =>
                      selectedDocumentIds.includes(document.id)
                    )
                    .map((document) => document.filename)
                    .join(', ') || `${selectedDocumentIds.length} selected`}
            </strong>
          </div>


          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">✦</div>
              <span className="eyebrow">
                KNOWLEDGE ASSISTANT
              </span>

              <h2>
                Your documents.<br />
                One intelligent assistant.
              </h2>

              <p>
                Upload your study materials, ask questions, and get
                answers grounded in your documents.
              </p>

              <div className="suggestions">
                <button
                  onClick={() => setQuestion('Summarize my documents')}
                >
                  <span>⌕</span>
                  Summarize my documents
                </button>

                <button
                  onClick={() => setQuestion('Explain a complex topic')}
                >
                  <span>✧</span>
                  Explain a complex topic
                </button>

                <button
                  onClick={() => setQuestion('Find specific information')}
                >
                  <span>↗</span>
                  Find specific information
                </button>
              </div>
            </div>
          ) : (
            <div className="messages">
              {messages.map((message, index) => (
                <div
                  className={`message message-${message.role}`}
                  key={index}
                >
                  <div className="message-role">
                    {message.role === 'user' ? 'You' : 'AI Assistant'}
                  </div>

                  <div className="message-content">
                    {message.content}
                  </div>

                  {message.sources && message.sources.length > 0 && (
                    <div className="message-sources">
                      <strong>
                        Sources ({message.sources.length})
                      </strong>

                      {message.sources.map((source, sourceIndex) => {
                        const document = documents.find(
                          (item) => item.id === source.document_id
                        )

                        return (
                          <details key={sourceIndex}>
                            <summary>
                              {document?.filename || 'Document'} — chunk{' '}
                              {source.chunk_index}
                            </summary>
                            <p>{source.content}</p>
                          </details>
                        )
                      })}
                    </div>
                  )}
                </div>
              ))}

              {asking && (
                <div className="message message-assistant">
                  <div className="message-role">AI Assistant</div>
                  <div className="message-content">
                    Thinking...
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="composer">
            <textarea
              placeholder="Ask a question about your documents..."
              rows={1}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleQuestionKeyDown}
              disabled={asking}
            />

            <div className="composer-bottom">
              <span>
                {asking
                  ? 'Generating answer...'
                  : 'Enter to send · Shift + Enter for new line'}
              </span>

              <button
                title="Send message"
                onClick={() => handleAskQuestion(question)}
                disabled={!question.trim() || asking}
              >
                ↑
              </button>
            </div>
          </div>

          <p className="disclaimer">
            AI-generated answers may contain errors. Always check the cited sources.
          </p>
        </section>
      </main>
    </div>
  )
}

export default App

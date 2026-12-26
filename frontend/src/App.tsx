import { useEffect, useRef, useState } from 'react'
import {
  getDocuments,
  uploadDocument,
  deleteDocument,
  type Document,
} from './api'
import './App.css'



function App() {

  const [documents, setDocuments] = useState<Document[]>([])
  const [loadingDocuments, setLoadingDocuments] = useState(true)
  const [documentsError, setDocumentsError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [deletingDocumentId, setDeletingDocumentId] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)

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
    const confirmed = window.confirm('Are you sure you want to delete this document?')

    if (!confirmed) return

    setDeletingDocumentId(documentId)
    setDeleteError(null)

    try {
      await deleteDocument(documentId)
      setDocuments((currentDocuments) =>
        currentDocuments.filter((document) => document.id !== documentId)
      )
    } catch (error) {
      setDeleteError(
        error instanceof Error ? error.message : 'Failed to delete document'
      )
    } finally {
      setDeletingDocumentId(null)
    }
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

        <button className="new-chat">+ New chat</button>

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
                    <strong title={document.filename}>
                      {document.filename}
                    </strong>
                    <span>{document.status}</span>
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
          <span>Workspace / <strong>New conversation</strong></span>
          <div className="model-label">
            <span className="status-dot" />
            AI Assistant
          </div>
        </header>

        <section className="chat">
          <div className="welcome">
            <div className="welcome-icon">✦</div>
            <span className="eyebrow">UNIVERSITY KNOWLEDGE ASSISTANT</span>
            <h2>Your documents.<br />One intelligent assistant.</h2>
            <p>
              Upload your study materials, ask questions, and get
              answers grounded in your documents.
            </p>

            <div className="suggestions">
              <button>
                <span>⌕</span>
                Summarize my documents
              </button>
              <button>
                <span>✧</span>
                Explain a complex topic
              </button>
              <button>
                <span>↗</span>
                Find specific information
              </button>
            </div>
          </div>

          <div className="composer">
            <textarea
              placeholder="Ask a question about your documents..."
              rows={1}
              disabled
            />
            <div className="composer-bottom">
              <span>Upload documents to get started</span>
              <button disabled title="Send message">↑</button>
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
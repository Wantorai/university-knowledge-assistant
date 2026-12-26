
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export interface Document {
  id: string
  filename: string
  file_type: string
  status: string
  created_at: string
}

export async function getDocuments(): Promise<Document[]> {
  const response = await fetch(`${API_URL}/documents`)

  if (!response.ok) {
    throw new Error(`Failed to fetch documents: ${response.status}`)
  }

  return response.json()
}

export async function uploadDocument(file: File): Promise<Document> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_URL}/documents/upload`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(error?.detail || `Upload failed: ${response.status}`)
  }

  return response.json()
}




export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`${API_URL}/documents/${documentId}`, {
    method: 'DELETE',
  })

  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(error?.detail || `Delete failed: ${response.status}`)
  }
}


import React, { useState, useEffect } from 'react'
import { FileText, Trash2, Eye, CheckCircle, Circle } from 'lucide-react'
import { documentsAPI } from '../services/api'
import './DocumentList.css'

function DocumentList({ selectedDocuments, setSelectedDocuments }) {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchDocuments = async () => {
    try {
      setLoading(true)
      const response = await documentsAPI.list()
      setDocuments(response.documents || [])
      setError(null)
    } catch (err) {
      setError('Failed to load documents')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDocuments()
  }, [])

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this document?')) {
      return
    }

    try {
      await documentsAPI.delete(id)
      setDocuments(documents.filter(doc => doc.id !== id))
      setSelectedDocuments(selectedDocuments.filter(docId => docId !== id))
    } catch (err) {
      alert('Failed to delete document')
      console.error(err)
    }
  }

  const toggleSelection = (id) => {
    if (selectedDocuments.includes(id)) {
      setSelectedDocuments(selectedDocuments.filter(docId => docId !== id))
    } else {
      setSelectedDocuments([...selectedDocuments, id])
    }
  }

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
  }

  if (loading) {
    return (
      <div className="card">
        <div className="loading">
          <div className="spinner"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <div className="document-list-header">
        <h2 className="card-title">
          <FileText size={24} />
          Documents ({documents.length})
        </h2>
        <button className="button button-secondary" onClick={fetchDocuments}>
          Refresh
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {documents.length === 0 ? (
        <div className="empty-state">
          <FileText size={48} color="#ccc" />
          <p>No documents uploaded yet</p>
          <p className="empty-hint">Upload your first document to get started</p>
        </div>
      ) : (
        <div className="document-grid">
          {documents.map((doc) => (
            <div
              key={doc.id}
              className={`document-card ${selectedDocuments.includes(doc.id) ? 'selected' : ''}`}
              onClick={() => toggleSelection(doc.id)}
            >
              <div className="document-card-header">
                <div className="document-icon">
                  <FileText size={20} />
                </div>
                <div className="document-actions">
                  {selectedDocuments.includes(doc.id) ? (
                    <CheckCircle size={20} color="#2563eb" />
                  ) : (
                    <Circle size={20} color="#ccc" />
                  )}
                </div>
              </div>

              <div className="document-card-body">
                <h3 className="document-name">{doc.filename}</h3>
                <p className="document-type">{doc.file_type.toUpperCase()}</p>
                <p className="document-size">{formatFileSize(doc.file_size)}</p>
                <p className="document-date">{formatDate(doc.uploaded_at)}</p>
                {doc.summary && (
                  <p className="document-summary">{doc.summary.substring(0, 100)}...</p>
                )}
              </div>

              <div className="document-card-footer">
                <button
                  className="icon-button"
                  onClick={(e) => {
                    e.stopPropagation()
                    // View document details
                  }}
                  title="View"
                >
                  <Eye size={16} />
                </button>
                <button
                  className="icon-button delete-button"
                  onClick={(e) => {
                    e.stopPropagation()
                    handleDelete(doc.id)
                  }}
                  title="Delete"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedDocuments.length > 0 && (
        <div className="selection-info">
          {selectedDocuments.length} document(s) selected
        </div>
      )}
    </div>
  )
}

export default DocumentList


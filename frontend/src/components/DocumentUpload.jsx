import React, { useState } from 'react'
import { Upload, FileText } from 'lucide-react'
import { documentsAPI } from '../services/api'
import './DocumentUpload.css'

function DocumentUpload({ onUploadSuccess }) {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null)

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0]
    if (selectedFile) {
      setFile(selectedFile)
      setMessage(null)
    }
  }

  const handleUpload = async () => {
    if (!file) {
      setMessage('Please select a file')
      setMessageType('error')
      return
    }

    setUploading(true)
    setMessage(null)

    try {
      const result = await documentsAPI.upload(file)
      setMessage('Document uploaded successfully!')
      setMessageType('success')
      setFile(null)
      document.getElementById('file-input').value = ''
      if (onUploadSuccess) {
        onUploadSuccess()
      }
    } catch (error) {
      setMessage(error.response?.data?.detail || 'Failed to upload document')
      setMessageType('error')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="card">
      <h2 className="card-title">
        <FileText size={24} />
        Upload Document
      </h2>
      
      <div className="upload-section">
        <div className="file-input-wrapper">
          <input
            id="file-input"
            type="file"
            accept=".pdf,.txt,.md,.docx"
            onChange={handleFileChange}
            className="file-input"
          />
          <label htmlFor="file-input" className="file-label">
            <Upload size={20} />
            {file ? file.name : 'Choose a file'}
          </label>
        </div>

        {file && (
          <div className="file-info">
            <p>Selected: {file.name}</p>
            <p>Size: {(file.size / 1024).toFixed(2)} KB</p>
          </div>
        )}

        <button
          className="button"
          onClick={handleUpload}
          disabled={!file || uploading}
        >
          {uploading ? 'Uploading...' : 'Upload Document'}
        </button>
      </div>

      {message && (
        <div className={messageType === 'error' ? 'error' : 'success'}>
          {message}
        </div>
      )}

      <div className="upload-hint">
        <p>Supported formats: PDF, TXT, MD, DOCX</p>
        <p>Maximum file size: 10MB</p>
      </div>
    </div>
  )
}

export default DocumentUpload


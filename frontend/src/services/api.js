import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Documents API
export const documentsAPI = {
  upload: async (file) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },

  list: async () => {
    const response = await api.get('/documents/')
    return response.data
  },

  get: async (id) => {
    const response = await api.get(`/documents/${id}`)
    return response.data
  },

  delete: async (id) => {
    const response = await api.delete(`/documents/${id}`)
    return response.data
  },

  summarize: async (id, maxLength = 500) => {
    const response = await api.post(`/documents/${id}/summarize`, { max_length: maxLength })
    return response.data
  },

  extractCitations: async (id) => {
    const response = await api.post(`/documents/${id}/citations`)
    return response.data
  },
}

// Research API
export const researchAPI = {
  askQuestion: async (question, documentIds = []) => {
    const response = await api.post('/research/ask', {
      question,
      document_ids: documentIds,
    })
    return response.data
  },

  generateOutline: async (topic, documentIds = []) => {
    const response = await api.post('/research/outline', {
      topic,
      document_ids: documentIds,
    })
    return response.data
  },

  compareDocuments: async (documentIds) => {
    const response = await api.post('/research/compare', {
      document_ids: documentIds,
    })
    return response.data
  },
}

// Chat API
export const chatAPI = {
  sendMessage: async (message, sessionId = null, documentIds = []) => {
    const response = await api.post('/chat/message', {
      message,
      session_id: sessionId,
      document_ids: documentIds,
    })
    return response.data
  },

  listSessions: async () => {
    const response = await api.get('/chat/sessions')
    return response.data
  },

  getSession: async (sessionId) => {
    const response = await api.get(`/chat/sessions/${sessionId}`)
    return response.data
  },

  deleteSession: async (sessionId) => {
    const response = await api.delete(`/chat/sessions/${sessionId}`)
    return response.data
  },
}

// Export API
export const exportAPI = {
  exportChat: async (sessionId, format = 'markdown') => {
    const response = await api.post(
      '/export/chat',
      { session_id: sessionId, format },
      { responseType: 'blob' }
    )
    return response.data
  },

  exportResearch: async (documentIds, format = 'markdown') => {
    const response = await api.post(
      '/export/research',
      { document_ids: documentIds, format },
      { responseType: 'blob' }
    )
    return response.data
  },
}

// Template API
export const templateAPI = {
  getTemplateTypes: async () => {
    const response = await api.get('/templates/types')
    return response.data
  },

  getTemplateStructure: async (templateType) => {
    const response = await api.get(`/templates/${templateType}`)
    return response.data
  },

  generateTemplate: async (templateType, topic, documentIds = []) => {
    const response = await api.post('/templates/generate', {
      template_type: templateType,
      topic,
      document_ids: documentIds,
    })
    return response.data
  },

  generateSection: async (section, topic, documentIds = [], previousSections = []) => {
    const response = await api.post('/templates/section', {
      section,
      topic,
      document_ids: documentIds,
      previous_sections: previousSections,
    })
    return response.data
  },
}

// Academic Search API
export const academicAPI = {
  search: async (query, limitPerSource = 50) => {
    const response = await api.get('/academic/search', {
      params: {
        query,
        limit_per_source: limitPerSource,
      },
    })
    return response.data
  },

  searchSemanticScholar: async (query, limit = 50) => {
    const response = await api.post('/academic/search/semantic-scholar', null, {
      params: { query, limit },
    })
    return response.data
  },

  searchArxiv: async (query, maxResults = 50) => {
    const response = await api.post('/academic/search/arxiv', null, {
      params: { query, max_results: maxResults },
    })
    return response.data
  },

  downloadPaper: async (pdfUrl, filename = null) => {
    const response = await api.post('/academic/download', {
      pdf_url: pdfUrl,
      filename,
    })
    return response.data
  },

  getPaperDetails: async (source, paperId) => {
    const response = await api.get(`/academic/paper/${source}/${paperId}`)
    return response.data
  },
}

export default api


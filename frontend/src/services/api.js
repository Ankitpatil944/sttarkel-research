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

// Writing Assistant API
export const writingAPI = {
  checkGrammar: async (text, style = 'academic') => {
    const response = await api.post('/writing/check-grammar', { text, style })
    return response.data
  },

  improveText: async (text, focus = null) => {
    const response = await api.post('/writing/improve-text', { text, focus })
    return response.data
  },

  getSuggestions: async (text, context = null) => {
    const response = await api.post('/writing/suggestions', null, {
      params: { text, context },
    })
    return response.data
  },

  getWordCount: async (text) => {
    const response = await api.post('/writing/word-count', { text })
    return response.data
  },

  analyzeTone: async (text) => {
    const response = await api.post('/writing/analyze-tone', { text })
    return response.data
  },

  getContextAwareSuggestions: async (text, context = null, sectionType = null) => {
    const response = await api.post('/writing/context-aware-suggestions', {
      text,
      context,
      section_type: sectionType,
    })
    return response.data
  },
}

// Plagiarism Checker API
export const plagiarismAPI = {
  check: async (text, documentIds = null, threshold = 0.7) => {
    const response = await api.post('/plagiarism/check', {
      text,
      document_ids: documentIds,
      threshold,
    })
    return response.data
  },

  checkExternal: async (text, sources = null) => {
    const response = await api.post('/plagiarism/check-external', {
      text,
      sources,
    })
    return response.data
  },
}

// Citation API (Enhanced)
export const citationsAPI = {
  create: async (documentId, citationData, formatStyle = 'apa') => {
    const response = await api.post('/citations/', {
      document_id: documentId,
      citation_data: citationData,
      format_style: formatStyle,
    })
    return response.data
  },

  list: async (documentId = null, formatStyle = null) => {
    const response = await api.get('/citations/', {
      params: { document_id: documentId, format_style: formatStyle },
    })
    return response.data
  },

  format: async (citationData, formatStyle = 'apa') => {
    const response = await api.post('/citations/format', citationData, {
      params: { format_style: formatStyle },
    })
    return response.data
  },

  exportBibliography: async (citationIds, formatStyle = 'apa') => {
    const response = await api.post('/citations/bibliography', {
      citation_ids: citationIds,
      format_style: formatStyle,
    })
    return response.data
  },

  extract: async (text) => {
    const response = await api.post('/citations/extract', { text })
    return response.data
  },

  validate: async (citationData) => {
    const response = await api.post('/citations/validate', { citation_data: citationData })
    return response.data
  },

  buildNetwork: async (citationIds) => {
    const response = await api.post('/citations/network', { citation_ids: citationIds })
    return response.data
  },

  autoGenerateBibliography: async (documentIds = null, formatStyle = 'apa') => {
    const response = await api.post('/citations/auto-bibliography', {
      document_ids: documentIds,
      format_style: formatStyle,
    })
    return response.data
  },
}

// Export API (Enhanced)
export const paperExportAPI = {
  exportPaper: async (title, author, sections, metadata = null, format = 'word') => {
    const response = await api.post(
      '/export/paper',
      {
        title,
        author,
        sections,
        metadata,
        format,
      },
      { responseType: 'blob' }
    )
    return response.data
  },
}

// Paper Analysis API
export const paperAnalysisAPI = {
  identifyGaps: async (paperContent, relatedPapers = null) => {
    const response = await api.post('/paper-analysis/research-gaps', {
      paper_content: paperContent,
      related_papers: relatedPapers,
    })
    return response.data
  },

  extractKeywords: async (paperContent, maxKeywords = 10) => {
    const response = await api.post('/paper-analysis/extract-keywords', {
      paper_content: paperContent,
      max_keywords: maxKeywords,
    })
    return response.data
  },

  generateAbstract: async (paperContent, maxLength = 250) => {
    const response = await api.post('/paper-analysis/generate-abstract', {
      paper_content: paperContent,
      max_length: maxLength,
    })
    return response.data
  },

  findRelatedPapers: async (paperContent, maxResults = 10) => {
    const response = await api.post('/paper-analysis/related-papers', {
      paper_content: paperContent,
      max_results: maxResults,
    })
    return response.data
  },
}

// Research Analysis API
export const researchAnalysisAPI = {
  extractData: async (paperContent, dataTypes = null) => {
    const response = await api.post('/research-analysis/extract-data', {
      paper_content: paperContent,
      data_types: dataTypes,
    })
    return response.data
  },

  analyzeMethodology: async (paperContent) => {
    const response = await api.post('/research-analysis/analyze-methodology', {
      paper_content: paperContent,
    })
    return response.data
  },

  suggestMethodology: async (researchQuestion, researchType = null) => {
    const response = await api.post('/research-analysis/suggest-methodology', {
      research_question: researchQuestion,
      research_type: researchType,
    })
    return response.data
  },

  generateHypothesis: async (researchTopic, context = null) => {
    const response = await api.post('/research-analysis/generate-hypothesis', {
      research_topic: researchTopic,
      context,
    })
    return response.data
  },

  generateResearchQuestions: async (researchTopic, context = null) => {
    const response = await api.post('/research-analysis/generate-research-questions', {
      research_topic: researchTopic,
      context,
    })
    return response.data
  },

  suggestStatisticalAnalysis: async (dataDescription, analysisType = null) => {
    const response = await api.post('/research-analysis/statistical-analysis', {
      data_description: dataDescription,
      analysis_type: analysisType,
    })
    return response.data
  },
}

export default api


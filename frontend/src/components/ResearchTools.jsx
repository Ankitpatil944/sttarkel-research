import React, { useState, useEffect } from 'react'
import { FileText, CheckCircle, Circle, Edit2, Eye, Download, FileDown } from 'lucide-react'
import { researchAPI, exportAPI, templateAPI } from '../services/api'
import ReactMarkdown from 'react-markdown'
import './ResearchTools.css'

function ResearchTools({ selectedDocuments, initialTab = null }) {
  const [activeTab, setActiveTab] = useState(initialTab || 'question')
  const [question, setQuestion] = useState('')
  const [topic, setTopic] = useState('')
  const [answer, setAnswer] = useState('')
  const [outline, setOutline] = useState('')
  const [comparison, setComparison] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  
  // Paper writing state
  const [paperStep, setPaperStep] = useState('template') // template, setup, generate, preview
  const [selectedTemplate, setSelectedTemplate] = useState(null)
  const [paperTopic, setPaperTopic] = useState('')
  const [paperSections, setPaperSections] = useState({})
  const [generatingSection, setGeneratingSection] = useState(null)
  const [editingSection, setEditingSection] = useState(null)
  const [showPreview, setShowPreview] = useState(false)
  const [templates, setTemplates] = useState([])

  // Handle initialTab prop changes
  useEffect(() => {
    if (initialTab && initialTab !== activeTab) {
      setActiveTab(initialTab)
    }
  }, [initialTab])

  // Load templates when paper tab is active
  useEffect(() => {
    if (activeTab === 'paper') {
      loadTemplates()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab])

  const handleAskQuestion = async () => {
    if (!question.trim()) return

    setLoading(true)
    setError(null)
    setAnswer('')

    try {
      const response = await researchAPI.askQuestion(question, selectedDocuments)
      setAnswer(response.answer)
    } catch (err) {
      if (err.response?.status === 429) {
        setError('Rate limit exceeded. Please wait a moment and try again. The Gemini API free tier has usage limits.')
      } else {
        setError(err.response?.data?.detail || 'Failed to get answer')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateOutline = async () => {
    if (!topic.trim()) return

    setLoading(true)
    setError(null)
    setOutline('')

    try {
      const response = await researchAPI.generateOutline(topic, selectedDocuments)
      setOutline(response.outline)
    } catch (err) {
      if (err.response?.status === 429) {
        setError('Rate limit exceeded. Please wait a moment and try again. The Gemini API free tier has usage limits.')
      } else {
        setError(err.response?.data?.detail || 'Failed to generate outline')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleCompareDocuments = async () => {
    if (selectedDocuments.length < 2) {
      setError('Please select at least 2 documents to compare')
      return
    }

    setLoading(true)
    setError(null)
    setComparison('')

    try {
      const response = await researchAPI.compareDocuments(selectedDocuments)
      setComparison(response.comparison)
    } catch (err) {
      if (err.response?.status === 429) {
        setError('Rate limit exceeded. Please wait a moment and try again. The Gemini API free tier has usage limits.')
      } else {
        setError(err.response?.data?.detail || 'Failed to compare documents')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleExport = async (format = 'markdown') => {
    if (selectedDocuments.length === 0) {
      alert('Please select documents to export')
      return
    }

    try {
      const blob = await exportAPI.exportResearch(selectedDocuments, format)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `research_export.${format === 'json' ? 'json' : format === 'txt' ? 'txt' : 'md'}`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      alert('Failed to export research')
      console.error(err)
    }
  }

  // Paper writing handlers
  const loadTemplates = async () => {
    try {
      const response = await templateAPI.getTemplateTypes()
      setTemplates(response.templates || [])
    } catch (err) {
      console.error('Failed to load templates:', err)
      // Set empty templates array so UI still shows
      setTemplates([])
    }
  }

  const handleTemplateSelect = async (templateType) => {
    try {
      const response = await templateAPI.getTemplateStructure(templateType)
      setSelectedTemplate({
        type: templateType,
        sections: response.structure.sections || []
      })
      setPaperStep('setup')
    } catch (err) {
      setError('Failed to load template structure')
    }
  }

  const handleStartPaper = () => {
    if (!paperTopic.trim()) {
      setError('Please enter a research topic')
      return
    }
    setPaperStep('generate')
    setPaperSections({})
  }

  const handleGenerateSection = async (sectionName) => {
    if (!paperTopic.trim()) return

    setGeneratingSection(sectionName)
    setError(null)

    try {
      // Get previous sections for context
      const previousSections = Object.entries(paperSections)
        .filter(([name]) => name !== sectionName)
        .map(([name, content]) => `${name}:\n${content}`)

      const response = await templateAPI.generateSection(
        sectionName,
        paperTopic,
        selectedDocuments,
        previousSections
      )

      setPaperSections(prev => ({
        ...prev,
        [sectionName]: response.content
      }))
    } catch (err) {
      if (err.response?.status === 429) {
        setError('Rate limit exceeded. Please wait a moment and try again.')
      } else {
        setError(err.response?.data?.detail || 'Failed to generate section')
      }
    } finally {
      setGeneratingSection(null)
    }
  }

  const handleEditSection = (sectionName, newContent) => {
    setPaperSections(prev => ({
      ...prev,
      [sectionName]: newContent
    }))
  }

  const handleExportPaper = (format) => {
    const sections = Object.entries(paperSections)
      .map(([name, content]) => `# ${name}\n\n${content}\n\n`)
      .join('\n')

    let blob, filename
    if (format === 'markdown') {
      blob = new Blob([sections], { type: 'text/markdown' })
      filename = `${paperTopic.replace(/\s+/g, '_')}_paper.md`
    } else if (format === 'txt') {
      blob = new Blob([sections], { type: 'text/plain' })
      filename = `${paperTopic.replace(/\s+/g, '_')}_paper.txt`
    } else {
      blob = new Blob([JSON.stringify({ topic: paperTopic, sections: paperSections }, null, 2)], { type: 'application/json' })
      filename = `${paperTopic.replace(/\s+/g, '_')}_paper.json`
    }

    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    window.URL.revokeObjectURL(url)
    document.body.removeChild(a)
  }

  const getCompletedSections = () => {
    return Object.keys(paperSections).length
  }

  const getProgress = () => {
    if (!selectedTemplate) return 0
    return Math.round((getCompletedSections() / selectedTemplate.sections.length) * 100)
  }

  return (
    <div className="research-tools">
      <div className="card">
        <h2 className="card-title">Research Tools</h2>

        {selectedDocuments.length === 0 && activeTab !== 'paper' && (
          <div className="warning">
            <p>⚠️ No documents selected. Select documents from the Documents page to use research tools.</p>
          </div>
        )}

        <div className="tabs">
          <button
            className={`tab ${activeTab === 'question' ? 'active' : ''}`}
            onClick={() => setActiveTab('question')}
          >
            Ask Question
          </button>
          <button
            className={`tab ${activeTab === 'outline' ? 'active' : ''}`}
            onClick={() => setActiveTab('outline')}
          >
            Generate Outline
          </button>
          <button
            className={`tab ${activeTab === 'compare' ? 'active' : ''}`}
            onClick={() => setActiveTab('compare')}
            disabled={selectedDocuments.length < 2}
          >
            Compare Documents
          </button>
          <button
            className={`tab ${activeTab === 'paper' ? 'active' : ''}`}
            onClick={() => setActiveTab('paper')}
          >
            Make Your Research Paper
          </button>
        </div>

        {error && <div className="error">{error}</div>}

        {activeTab === 'question' && (
          <div className="tool-section">
            <div className="input-group">
              <label>Research Question</label>
              <textarea
                className="textarea"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Enter your research question..."
                rows={4}
              />
              <button
                className="button"
                onClick={handleAskQuestion}
                disabled={!question.trim() || loading || selectedDocuments.length === 0}
              >
                {loading ? 'Processing...' : 'Ask Question'}
              </button>
            </div>

            {answer && (
              <div className="result-section">
                <h3>Answer</h3>
                <div className="result-content">
                  <ReactMarkdown>{answer}</ReactMarkdown>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'outline' && (
          <div className="tool-section">
            <div className="input-group">
              <label>Research Topic</label>
              <input
                type="text"
                className="input"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Enter research topic..."
              />
              <button
                className="button"
                onClick={handleGenerateOutline}
                disabled={!topic.trim() || loading}
              >
                {loading ? 'Generating...' : 'Generate Outline'}
              </button>
            </div>

            {outline && (
              <div className="result-section">
                <h3>Research Outline</h3>
                <div className="result-content">
                  <ReactMarkdown>{outline}</ReactMarkdown>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'compare' && (
          <div className="tool-section">
            <div className="input-group">
              <p>Compare {selectedDocuments.length} selected document(s)</p>
              <button
                className="button"
                onClick={handleCompareDocuments}
                disabled={selectedDocuments.length < 2 || loading}
              >
                {loading ? 'Comparing...' : 'Compare Documents'}
              </button>
            </div>

            {comparison && (
              <div className="result-section">
                <h3>Comparison Results</h3>
                <div className="result-content">
                  <ReactMarkdown>{comparison}</ReactMarkdown>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'paper' && (
          <div className="paper-writing-section">
            {paperStep === 'template' && (
              <div className="template-selection">
                <h3>Choose a Paper Template</h3>
                <p className="template-hint">Select a template that matches your research type</p>
                <div className="template-grid">
                  <div
                    className={`template-card ${selectedTemplate?.type === 'standard' ? 'selected' : ''}`}
                    onClick={() => handleTemplateSelect('standard')}
                  >
                    <h4>Standard Research Paper</h4>
                    <p>Full academic paper with all sections</p>
                    <div className="template-sections">
                      <span>9 sections</span>
                    </div>
                  </div>
                  <div
                    className={`template-card ${selectedTemplate?.type === 'short' ? 'selected' : ''}`}
                    onClick={() => handleTemplateSelect('short')}
                  >
                    <h4>Short Paper</h4>
                    <p>Condensed format for brief research</p>
                    <div className="template-sections">
                      <span>7 sections</span>
                    </div>
                  </div>
                  <div
                    className={`template-card ${selectedTemplate?.type === 'review' ? 'selected' : ''}`}
                    onClick={() => handleTemplateSelect('review')}
                  >
                    <h4>Literature Review</h4>
                    <p>Comprehensive review of existing research</p>
                    <div className="template-sections">
                      <span>8 sections</span>
                    </div>
                  </div>
                  <div
                    className={`template-card ${selectedTemplate?.type === 'case_study' ? 'selected' : ''}`}
                    onClick={() => handleTemplateSelect('case_study')}
                  >
                    <h4>Case Study</h4>
                    <p>Detailed analysis of specific cases</p>
                    <div className="template-sections">
                      <span>8 sections</span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {paperStep === 'setup' && selectedTemplate && (
              <div className="paper-setup">
                <h3>Setup Your Research Paper</h3>
                <div className="input-group">
                  <label>Research Topic / Title</label>
                  <input
                    type="text"
                    className="input"
                    value={paperTopic}
                    onChange={(e) => setPaperTopic(e.target.value)}
                    placeholder="e.g., Machine Learning Applications in Healthcare"
                  />
                </div>
                <div className="selected-docs-info">
                  <p>
                    {selectedDocuments.length > 0
                      ? `Using ${selectedDocuments.length} document(s) as reference`
                      : 'No documents selected (optional but recommended)'}
                  </p>
                </div>
                <div className="template-preview">
                  <h4>Paper Structure:</h4>
                  <ul>
                    {selectedTemplate.sections.map((section, idx) => (
                      <li key={idx}>{section}</li>
                    ))}
                  </ul>
                </div>
                <button
                  className="button"
                  onClick={handleStartPaper}
                  disabled={!paperTopic.trim()}
                >
                  Start Writing Paper
                </button>
                <button
                  className="button button-secondary"
                  onClick={() => {
                    setPaperStep('template')
                    setSelectedTemplate(null)
                    setPaperTopic('')
                  }}
                >
                  Back to Templates
                </button>
              </div>
            )}

            {paperStep === 'generate' && selectedTemplate && (
              <div className="paper-generation">
                <div className="paper-header">
                  <div>
                    <h3>{paperTopic}</h3>
                    <p className="paper-progress">
                      Progress: {getCompletedSections()} / {selectedTemplate.sections.length} sections ({getProgress()}%)
                    </p>
                  </div>
                  <div className="paper-actions-top">
                    <button
                      className="button button-secondary"
                      onClick={() => setShowPreview(!showPreview)}
                    >
                      <Eye size={16} />
                      {showPreview ? 'Hide' : 'Show'} Preview
                    </button>
                    {getCompletedSections() > 0 && (
                      <button
                        className="button button-secondary"
                        onClick={() => handleExportPaper('markdown')}
                      >
                        <Download size={16} />
                        Export
                      </button>
                    )}
                  </div>
                </div>

                {showPreview && (
                  <div className="paper-preview">
                    <h4>Full Paper Preview</h4>
                    <div className="preview-content">
                      {selectedTemplate.sections.map((sectionName, idx) => (
                        <div key={idx} className="preview-section">
                          <h5>{sectionName}</h5>
                          {paperSections[sectionName] ? (
                            <ReactMarkdown>{paperSections[sectionName]}</ReactMarkdown>
                          ) : (
                            <p className="preview-placeholder">Not generated yet</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="sections-list">
                  {selectedTemplate.sections.map((sectionName, idx) => (
                    <div key={idx} className="section-item">
                      <div className="section-header">
                        <div className="section-info">
                          {paperSections[sectionName] ? (
                            <CheckCircle size={20} color="#2563eb" />
                          ) : (
                            <Circle size={20} color="#ccc" />
                          )}
                          <h4>{sectionName}</h4>
                        </div>
                        <div className="section-actions">
                          {!paperSections[sectionName] ? (
                            <button
                              className="button"
                              onClick={() => handleGenerateSection(sectionName)}
                              disabled={generatingSection === sectionName || generatingSection !== null}
                            >
                              {generatingSection === sectionName ? 'Generating...' : 'Generate'}
                            </button>
                          ) : (
                            <>
                              <button
                                className="button button-secondary"
                                onClick={() => setEditingSection(editingSection === sectionName ? null : sectionName)}
                              >
                                <Edit2 size={16} />
                                {editingSection === sectionName ? 'Cancel' : 'Edit'}
                              </button>
                              <button
                                className="button button-secondary"
                                onClick={() => handleGenerateSection(sectionName)}
                                disabled={generatingSection === sectionName || generatingSection !== null}
                              >
                                Regenerate
                              </button>
                            </>
                          )}
                        </div>
                      </div>

                      {editingSection === sectionName ? (
                        <div className="section-editor">
                          <textarea
                            className="textarea"
                            value={paperSections[sectionName]}
                            onChange={(e) => handleEditSection(sectionName, e.target.value)}
                            rows={10}
                          />
                          <button
                            className="button"
                            onClick={() => setEditingSection(null)}
                          >
                            Save Changes
                          </button>
                        </div>
                      ) : paperSections[sectionName] ? (
                        <div className="section-content">
                          <ReactMarkdown>{paperSections[sectionName]}</ReactMarkdown>
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>

                {getCompletedSections() > 0 && (
                  <div className="export-section">
                    <h3>Export Your Paper</h3>
                    <div className="export-buttons">
                      <button
                        className="button button-secondary"
                        onClick={() => handleExportPaper('markdown')}
                      >
                        <FileDown size={16} />
                        Export as Markdown
                      </button>
                      <button
                        className="button button-secondary"
                        onClick={() => handleExportPaper('txt')}
                      >
                        <FileDown size={16} />
                        Export as Text
                      </button>
                      <button
                        className="button button-secondary"
                        onClick={() => handleExportPaper('json')}
                      >
                        <FileDown size={16} />
                        Export as JSON
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {selectedDocuments.length > 0 && activeTab !== 'paper' && (
          <div className="export-section">
            <h3>Export Research</h3>
            <div className="export-buttons">
              <button
                className="button button-secondary"
                onClick={() => handleExport('markdown')}
              >
                Export as Markdown
              </button>
              <button
                className="button button-secondary"
                onClick={() => handleExport('json')}
              >
                Export as JSON
              </button>
              <button
                className="button button-secondary"
                onClick={() => handleExport('txt')}
              >
                Export as Text
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default ResearchTools


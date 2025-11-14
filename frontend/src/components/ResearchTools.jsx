import React, { useState, useEffect } from 'react'
import { FileText, CheckCircle, Circle, Edit2, Eye, Download, FileDown } from 'lucide-react'
import { researchAPI, exportAPI, templateAPI, writingAPI, plagiarismAPI, paperExportAPI, paperAnalysisAPI, researchAnalysisAPI } from '../services/api'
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

  // Writing analysis state
  const [textToAnalyze, setTextToAnalyze] = useState('')
  const [wordCountStats, setWordCountStats] = useState(null)
  const [toneAnalysis, setToneAnalysis] = useState(null)
  const [grammarCheck, setGrammarCheck] = useState(null)
  const [writingSuggestions, setWritingSuggestions] = useState([])

  // Plagiarism checker state
  const [textToCheck, setTextToCheck] = useState('')
  const [plagiarismResults, setPlagiarismResults] = useState(null)
  const [externalCheckResults, setExternalCheckResults] = useState(null)

  // Paper analysis state
  const [paperContent, setPaperContent] = useState('')
  const [researchGaps, setResearchGaps] = useState(null)
  const [extractedKeywords, setExtractedKeywords] = useState([])
  const [generatedAbstract, setGeneratedAbstract] = useState(null)
  const [relatedPapers, setRelatedPapers] = useState([])

  // Research analysis state
  const [researchQuestion, setResearchQuestion] = useState('')
  const [researchTopic, setResearchTopic] = useState('')
  const [methodologyAnalysis, setMethodologyAnalysis] = useState(null)
  const [suggestedMethodology, setSuggestedMethodology] = useState(null)
  const [hypotheses, setHypotheses] = useState(null)
  const [researchQuestions, setResearchQuestions] = useState([])
  const [statisticalAnalysis, setStatisticalAnalysis] = useState(null)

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

  const handleExportPaper = async (format) => {
    try {
      if (format === 'word' || format === 'pdf' || format === 'latex') {
        // Use the new export API for Word, PDF, LaTeX
        const blob = await paperExportAPI.exportPaper(
          paperTopic,
          'Author Name', // You can add author input later
          paperSections,
          { keywords: [] },
          format
        )
        const filename = `${paperTopic.replace(/\s+/g, '_')}_paper.${format === 'word' ? 'docx' : format === 'pdf' ? 'pdf' : 'tex'}`
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = filename
        document.body.appendChild(a)
        a.click()
        window.URL.revokeObjectURL(url)
        document.body.removeChild(a)
      } else {
        // Fallback for markdown, txt, json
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
    } catch (err) {
      setError(`Failed to export paper: ${err.message}`)
    }
  }

  const getCompletedSections = () => {
    return Object.keys(paperSections).length
  }

  const getProgress = () => {
    if (!selectedTemplate) return 0
    return Math.round((getCompletedSections() / selectedTemplate.sections.length) * 100)
  }

  // Writing analysis handlers
  const handleWordCount = async () => {
    if (!textToAnalyze.trim()) return
    try {
      setLoading(true)
      const stats = await writingAPI.getWordCount(textToAnalyze)
      setWordCountStats(stats)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to get word count')
    } finally {
      setLoading(false)
    }
  }

  const handleToneAnalysis = async () => {
    if (!textToAnalyze.trim()) return
    try {
      setLoading(true)
      const result = await writingAPI.analyzeTone(textToAnalyze)
      setToneAnalysis(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze tone')
    } finally {
      setLoading(false)
    }
  }

  const handleGrammarCheck = async () => {
    if (!textToAnalyze.trim()) return
    try {
      setLoading(true)
      const result = await writingAPI.checkGrammar(textToAnalyze)
      setGrammarCheck(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to check grammar')
    } finally {
      setLoading(false)
    }
  }

  const handleGetSuggestions = async () => {
    if (!textToAnalyze.trim()) return
    try {
      setLoading(true)
      const result = await writingAPI.getContextAwareSuggestions(textToAnalyze)
      setWritingSuggestions(result.suggestions || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to get suggestions')
    } finally {
      setLoading(false)
    }
  }

  // Plagiarism checker handlers
  const handlePlagiarismCheck = async () => {
    if (!textToCheck.trim()) return
    try {
      setLoading(true)
      const result = await plagiarismAPI.check(textToCheck, selectedDocuments.length > 0 ? selectedDocuments : null)
      setPlagiarismResults(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to check plagiarism')
    } finally {
      setLoading(false)
    }
  }

  const handleExternalCheck = async () => {
    if (!textToCheck.trim()) return
    try {
      setLoading(true)
      const result = await plagiarismAPI.checkExternal(textToCheck)
      setExternalCheckResults(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to check external sources')
    } finally {
      setLoading(false)
    }
  }

  // Paper analysis handlers
  const handleIdentifyGaps = async () => {
    if (!paperContent.trim()) return
    try {
      setLoading(true)
      const result = await paperAnalysisAPI.identifyGaps(paperContent)
      setResearchGaps(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to identify research gaps')
    } finally {
      setLoading(false)
    }
  }

  const handleExtractKeywords = async () => {
    if (!paperContent.trim()) return
    try {
      setLoading(true)
      const result = await paperAnalysisAPI.extractKeywords(paperContent, 10)
      setExtractedKeywords(result.keywords || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to extract keywords')
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateAbstract = async () => {
    if (!paperContent.trim()) return
    try {
      setLoading(true)
      const result = await paperAnalysisAPI.generateAbstract(paperContent)
      setGeneratedAbstract(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate abstract')
    } finally {
      setLoading(false)
    }
  }

  const handleFindRelatedPapers = async () => {
    if (!paperContent.trim()) return
    try {
      setLoading(true)
      const result = await paperAnalysisAPI.findRelatedPapers(paperContent, 10)
      setRelatedPapers(result.papers || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to find related papers')
    } finally {
      setLoading(false)
    }
  }

  // Research analysis handlers
  const handleAnalyzeMethodology = async () => {
    if (!paperContent.trim()) return
    try {
      setLoading(true)
      const result = await researchAnalysisAPI.analyzeMethodology(paperContent)
      setMethodologyAnalysis(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze methodology')
    } finally {
      setLoading(false)
    }
  }

  const handleSuggestMethodology = async () => {
    if (!researchQuestion.trim()) return
    try {
      setLoading(true)
      const result = await researchAnalysisAPI.suggestMethodology(researchQuestion)
      setSuggestedMethodology(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to suggest methodology')
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateHypothesis = async () => {
    if (!researchTopic.trim()) return
    try {
      setLoading(true)
      const result = await researchAnalysisAPI.generateHypothesis(researchTopic)
      setHypotheses(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate hypotheses')
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateResearchQuestions = async () => {
    if (!researchTopic.trim()) return
    try {
      setLoading(true)
      const result = await researchAnalysisAPI.generateResearchQuestions(researchTopic)
      setResearchQuestions(result.questions || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate research questions')
    } finally {
      setLoading(false)
    }
  }

  const handleSuggestStatisticalAnalysis = async () => {
    if (!paperContent.trim()) return
    try {
      setLoading(true)
      const result = await researchAnalysisAPI.suggestStatisticalAnalysis(paperContent)
      setStatisticalAnalysis(result)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to suggest statistical analysis')
    } finally {
      setLoading(false)
    }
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
          <button
            className={`tab ${activeTab === 'writing' ? 'active' : ''}`}
            onClick={() => setActiveTab('writing')}
          >
            Writing Analysis
          </button>
          <button
            className={`tab ${activeTab === 'plagiarism' ? 'active' : ''}`}
            onClick={() => setActiveTab('plagiarism')}
          >
            Plagiarism Checker
          </button>
          <button
            className={`tab ${activeTab === 'paper-analysis' ? 'active' : ''}`}
            onClick={() => setActiveTab('paper-analysis')}
          >
            Paper Analysis
          </button>
          <button
            className={`tab ${activeTab === 'research-analysis' ? 'active' : ''}`}
            onClick={() => setActiveTab('research-analysis')}
          >
            Research Analysis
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
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <button
                          className="button button-secondary"
                          onClick={() => handleExportPaper('word')}
                        >
                          <Download size={16} />
                          Word
                        </button>
                        <button
                          className="button button-secondary"
                          onClick={() => handleExportPaper('pdf')}
                        >
                          <Download size={16} />
                          PDF
                        </button>
                      </div>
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
                        className="button"
                        onClick={() => handleExportPaper('word')}
                      >
                        <FileDown size={16} />
                        Export as Word
                      </button>
                      <button
                        className="button"
                        onClick={() => handleExportPaper('pdf')}
                      >
                        <FileDown size={16} />
                        Export as PDF
                      </button>
                      <button
                        className="button"
                        onClick={() => handleExportPaper('latex')}
                      >
                        <FileDown size={16} />
                        Export as LaTeX
                      </button>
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
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Writing Analysis Tab */}
        {activeTab === 'writing' && (
          <div className="tool-section">
            <div className="input-group">
              <label>Text to Analyze</label>
              <textarea
                className="textarea"
                value={textToAnalyze}
                onChange={(e) => setTextToAnalyze(e.target.value)}
                placeholder="Paste your text here for analysis..."
                rows={8}
              />
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <button
                  className="button"
                  onClick={handleWordCount}
                  disabled={!textToAnalyze.trim() || loading}
                >
                  {loading ? 'Analyzing...' : 'Word Count & Stats'}
                </button>
                <button
                  className="button"
                  onClick={handleToneAnalysis}
                  disabled={!textToAnalyze.trim() || loading}
                >
                  {loading ? 'Analyzing...' : 'Analyze Tone'}
                </button>
                <button
                  className="button"
                  onClick={handleGrammarCheck}
                  disabled={!textToAnalyze.trim() || loading}
                >
                  {loading ? 'Checking...' : 'Check Grammar'}
                </button>
                <button
                  className="button"
                  onClick={handleGetSuggestions}
                  disabled={!textToAnalyze.trim() || loading}
                >
                  {loading ? 'Getting...' : 'Get Suggestions'}
                </button>
              </div>
            </div>

            {wordCountStats && (
              <div className="result-section">
                <h3>Word Count & Statistics</h3>
                <div className="result-content">
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginTop: '16px' }}>
                    <div><strong>Word Count:</strong> {wordCountStats.word_count}</div>
                    <div><strong>Characters:</strong> {wordCountStats.character_count}</div>
                    <div><strong>Sentences:</strong> {wordCountStats.sentence_count}</div>
                    <div><strong>Paragraphs:</strong> {wordCountStats.paragraph_count}</div>
                    <div><strong>Reading Time:</strong> {wordCountStats.reading_time_minutes} min</div>
                    {wordCountStats.flesch_reading_ease && (
                      <div><strong>Flesch Reading Ease:</strong> {wordCountStats.flesch_reading_ease}</div>
                    )}
                    {wordCountStats.flesch_kincaid_grade && (
                      <div><strong>Flesch-Kincaid Grade:</strong> {wordCountStats.flesch_kincaid_grade}</div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {toneAnalysis && (
              <div className="result-section">
                <h3>Tone Analysis</h3>
                <div className="result-content">
                  <p><strong>Formality Level:</strong> {toneAnalysis.formality_level}</p>
                  <ReactMarkdown>{toneAnalysis.analysis}</ReactMarkdown>
                  {toneAnalysis.recommendations && toneAnalysis.recommendations.length > 0 && (
                    <div>
                      <h4>Recommendations:</h4>
                      <ul>
                        {toneAnalysis.recommendations.map((rec, idx) => (
                          <li key={idx}>{rec}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {grammarCheck && (
              <div className="result-section">
                <h3>Grammar & Style Check</h3>
                <div className="result-content">
                  <p><strong>Quality Score:</strong> {grammarCheck.score}/100</p>
                  <ReactMarkdown>{grammarCheck.feedback}</ReactMarkdown>
                  {grammarCheck.issues && grammarCheck.issues.length > 0 && (
                    <div>
                      <h4>Issues Found:</h4>
                      <ul>
                        {grammarCheck.issues.map((issue, idx) => (
                          <li key={idx}>{issue.description}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {writingSuggestions.length > 0 && (
              <div className="result-section">
                <h3>Writing Suggestions</h3>
                <div className="result-content">
                  <ul>
                    {writingSuggestions.map((suggestion, idx) => (
                      <li key={idx}>
                        {suggestion.location && <strong>{suggestion.location}:</strong>} {suggestion.text}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Plagiarism Checker Tab */}
        {activeTab === 'plagiarism' && (
          <div className="tool-section">
            <div className="input-group">
              <label>Text to Check</label>
              <textarea
                className="textarea"
                value={textToCheck}
                onChange={(e) => setTextToCheck(e.target.value)}
                placeholder="Paste the text you want to check for plagiarism..."
                rows={8}
              />
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  className="button"
                  onClick={handlePlagiarismCheck}
                  disabled={!textToCheck.trim() || loading}
                >
                  {loading ? 'Checking...' : 'Check Against Documents'}
                </button>
                <button
                  className="button"
                  onClick={handleExternalCheck}
                  disabled={!textToCheck.trim() || loading}
                >
                  {loading ? 'Checking...' : 'Check External Sources'}
                </button>
              </div>
            </div>

            {plagiarismResults && (
              <div className="result-section">
                <h3>Plagiarism Check Results</h3>
                <div className="result-content">
                  <p><strong>Overall Similarity:</strong> {plagiarismResults.overall_similarity}%</p>
                  <p><strong>Matches Found:</strong> {plagiarismResults.match_count}</p>
                  {plagiarismResults.matches && plagiarismResults.matches.length > 0 && (
                    <div>
                      <h4>Matching Documents:</h4>
                      {plagiarismResults.matches.map((match, idx) => (
                        <div key={idx} style={{ marginBottom: '16px', padding: '12px', border: '1px solid #e5e7eb', borderRadius: '8px' }}>
                          <p><strong>{match.filename}</strong> - {match.similarity_score * 100}% similar</p>
                          {match.matching_passages && match.matching_passages.length > 0 && (
                            <div>
                              <strong>Matching Passages:</strong>
                              <ul>
                                {match.matching_passages.slice(0, 3).map((passage, pidx) => (
                                  <li key={pidx} style={{ fontSize: '0.9em', marginTop: '8px' }}>
                                    {passage.text.substring(0, 200)}...
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {externalCheckResults && (
              <div className="result-section">
                <h3>External Source Check</h3>
                <div className="result-content">
                  <p><strong>Risk Level:</strong> {externalCheckResults.risk_level}</p>
                  {externalCheckResults.analysis && (
                    <ReactMarkdown>{externalCheckResults.analysis}</ReactMarkdown>
                  )}
                  {externalCheckResults.recommendations && externalCheckResults.recommendations.length > 0 && (
                    <div>
                      <h4>Recommendations:</h4>
                      <ul>
                        {externalCheckResults.recommendations.map((rec, idx) => (
                          <li key={idx}>{rec}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Paper Analysis Tab */}
        {activeTab === 'paper-analysis' && (
          <div className="tool-section">
            <div className="input-group">
              <label>Paper Content</label>
              <textarea
                className="textarea"
                value={paperContent}
                onChange={(e) => setPaperContent(e.target.value)}
                placeholder="Paste your research paper content here..."
                rows={10}
              />
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <button
                  className="button"
                  onClick={handleIdentifyGaps}
                  disabled={!paperContent.trim() || loading}
                >
                  {loading ? 'Analyzing...' : 'Identify Research Gaps'}
                </button>
                <button
                  className="button"
                  onClick={handleExtractKeywords}
                  disabled={!paperContent.trim() || loading}
                >
                  {loading ? 'Extracting...' : 'Extract Keywords'}
                </button>
                <button
                  className="button"
                  onClick={handleGenerateAbstract}
                  disabled={!paperContent.trim() || loading}
                >
                  {loading ? 'Generating...' : 'Generate Abstract'}
                </button>
                <button
                  className="button"
                  onClick={handleFindRelatedPapers}
                  disabled={!paperContent.trim() || loading}
                >
                  {loading ? 'Searching...' : 'Find Related Papers'}
                </button>
              </div>
            </div>

            {researchGaps && (
              <div className="result-section">
                <h3>Research Gaps</h3>
                <div className="result-content">
                  <p><strong>Gaps Found:</strong> {researchGaps.gap_count}</p>
                  <ReactMarkdown>{researchGaps.analysis}</ReactMarkdown>
                  {researchGaps.gaps && researchGaps.gaps.length > 0 && (
                    <div>
                      <h4>Identified Gaps:</h4>
                      <ul>
                        {researchGaps.gaps.map((gap, idx) => (
                          <li key={idx}>
                            <strong>{gap.category}:</strong> {gap.description}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {extractedKeywords.length > 0 && (
              <div className="result-section">
                <h3>Extracted Keywords</h3>
                <div className="result-content">
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {extractedKeywords.map((kw, idx) => (
                      <span key={idx} style={{ padding: '6px 12px', background: '#2563eb', color: 'white', borderRadius: '20px', fontSize: '0.9em' }}>
                        {kw.keyword} ({Math.round(kw.relevance * 100)}%)
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {generatedAbstract && (
              <div className="result-section">
                <h3>Generated Abstract</h3>
                <div className="result-content">
                  <p><strong>Word Count:</strong> {generatedAbstract.word_count}</p>
                  <ReactMarkdown>{generatedAbstract.abstract}</ReactMarkdown>
                </div>
              </div>
            )}

            {relatedPapers.length > 0 && (
              <div className="result-section">
                <h3>Related Papers</h3>
                <div className="result-content">
                  {relatedPapers.map((paper, idx) => (
                    <div key={idx} style={{ marginBottom: '16px', padding: '12px', border: '1px solid #e5e7eb', borderRadius: '8px' }}>
                      <h4>{paper.title}</h4>
                      {paper.authors && <p><strong>Authors:</strong> {Array.isArray(paper.authors) ? paper.authors.join(', ') : paper.authors}</p>}
                      {paper.year && <p><strong>Year:</strong> {paper.year}</p>}
                      {paper.abstract && <p>{paper.abstract.substring(0, 200)}...</p>}
                      {paper.url && <a href={paper.url} target="_blank" rel="noopener noreferrer">View Paper</a>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Research Analysis Tab */}
        {activeTab === 'research-analysis' && (
          <div className="tool-section">
            <div className="input-group">
              <label>Research Topic or Question</label>
              <input
                type="text"
                className="input"
                value={researchTopic}
                onChange={(e) => setResearchTopic(e.target.value)}
                placeholder="Enter research topic..."
                style={{ marginBottom: '16px' }}
              />
              <label>Research Question (for methodology suggestion)</label>
              <textarea
                className="textarea"
                value={researchQuestion}
                onChange={(e) => setResearchQuestion(e.target.value)}
                placeholder="Enter your research question..."
                rows={4}
                style={{ marginBottom: '16px' }}
              />
              <label>Paper Content (for methodology analysis)</label>
              <textarea
                className="textarea"
                value={paperContent}
                onChange={(e) => setPaperContent(e.target.value)}
                placeholder="Paste paper content for methodology analysis..."
                rows={6}
              />
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '16px' }}>
                <button
                  className="button"
                  onClick={handleSuggestMethodology}
                  disabled={!researchQuestion.trim() || loading}
                >
                  {loading ? 'Suggesting...' : 'Suggest Methodology'}
                </button>
                <button
                  className="button"
                  onClick={handleAnalyzeMethodology}
                  disabled={!paperContent.trim() || loading}
                >
                  {loading ? 'Analyzing...' : 'Analyze Methodology'}
                </button>
                <button
                  className="button"
                  onClick={handleGenerateHypothesis}
                  disabled={!researchTopic.trim() || loading}
                >
                  {loading ? 'Generating...' : 'Generate Hypotheses'}
                </button>
                <button
                  className="button"
                  onClick={handleGenerateResearchQuestions}
                  disabled={!researchTopic.trim() || loading}
                >
                  {loading ? 'Generating...' : 'Generate Research Questions'}
                </button>
                <button
                  className="button"
                  onClick={handleSuggestStatisticalAnalysis}
                  disabled={!paperContent.trim() || loading}
                >
                  {loading ? 'Analyzing...' : 'Suggest Statistical Analysis'}
                </button>
              </div>
            </div>

            {suggestedMethodology && (
              <div className="result-section">
                <h3>Suggested Methodology</h3>
                <div className="result-content">
                  <p><strong>Recommended Design:</strong> {suggestedMethodology.recommended_design}</p>
                  <ReactMarkdown>{suggestedMethodology.suggestion}</ReactMarkdown>
                  {suggestedMethodology.key_considerations && suggestedMethodology.key_considerations.length > 0 && (
                    <div>
                      <h4>Key Considerations:</h4>
                      <ul>
                        {suggestedMethodology.key_considerations.map((consideration, idx) => (
                          <li key={idx}>{consideration}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {methodologyAnalysis && (
              <div className="result-section">
                <h3>Methodology Analysis</h3>
                <div className="result-content">
                  <p><strong>Methodology Type:</strong> {methodologyAnalysis.methodology_type}</p>
                  <ReactMarkdown>{methodologyAnalysis.analysis}</ReactMarkdown>
                  {methodologyAnalysis.key_methods && methodologyAnalysis.key_methods.length > 0 && (
                    <div>
                      <h4>Key Methods:</h4>
                      <ul>
                        {methodologyAnalysis.key_methods.map((method, idx) => (
                          <li key={idx}>{method}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {hypotheses && (
              <div className="result-section">
                <h3>Research Hypotheses</h3>
                <div className="result-content">
                  <p><strong>Main Hypothesis:</strong> {hypotheses.main_hypothesis}</p>
                  <ReactMarkdown>{hypotheses.hypotheses}</ReactMarkdown>
                  {hypotheses.testable_predictions && hypotheses.testable_predictions.length > 0 && (
                    <div>
                      <h4>Testable Predictions:</h4>
                      <ul>
                        {hypotheses.testable_predictions.map((prediction, idx) => (
                          <li key={idx}>{prediction}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {researchQuestions.length > 0 && (
              <div className="result-section">
                <h3>Generated Research Questions</h3>
                <div className="result-content">
                  <ol>
                    {researchQuestions.map((q, idx) => (
                      <li key={idx} style={{ marginBottom: '8px' }}>{q}</li>
                    ))}
                  </ol>
                </div>
              </div>
            )}

            {statisticalAnalysis && (
              <div className="result-section">
                <h3>Statistical Analysis Suggestions</h3>
                <div className="result-content">
                  <ReactMarkdown>{statisticalAnalysis.analysis}</ReactMarkdown>
                  {statisticalAnalysis.recommended_tests && statisticalAnalysis.recommended_tests.length > 0 && (
                    <div>
                      <h4>Recommended Tests:</h4>
                      <ul>
                        {statisticalAnalysis.recommended_tests.map((test, idx) => (
                          <li key={idx}>{test}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {statisticalAnalysis.software_suggestions && statisticalAnalysis.software_suggestions.length > 0 && (
                    <div>
                      <h4>Software Suggestions:</h4>
                      <ul>
                        {statisticalAnalysis.software_suggestions.map((software, idx) => (
                          <li key={idx}>{software}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {selectedDocuments.length > 0 && activeTab !== 'paper' && activeTab !== 'writing' && activeTab !== 'plagiarism' && activeTab !== 'paper-analysis' && activeTab !== 'research-analysis' && (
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


import React, { useState } from 'react'
import { Search, BookOpen, Download } from 'lucide-react'
import { academicAPI } from '../services/api'
import './AcademicSearch.css'

function AcademicSearch() {
  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)
  const [downloading, setDownloading] = useState({})

  const handleSearch = async () => {
    if (!query.trim()) return

    setSearching(true)
    setError(null)
    setResults(null)

    try {
      // Search with default limit of 50 per source (arXiv and Semantic Scholar)
      const response = await academicAPI.search(query, 50)
      setResults(response)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to search academic databases')
      console.error(err)
    } finally {
      setSearching(false)
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch()
    }
  }

  const handleDownload = async (paper) => {
    if (!paper.pdf_url) {
      alert('PDF not available for this paper')
      return
    }

    setDownloading({ ...downloading, [paper.paper_id]: true })

    try {
      const result = await academicAPI.downloadPaper(paper.pdf_url, paper.title)
      alert(`Paper "${result.filename}" downloaded and added to your documents!`)
      // Optionally refresh document list
      window.location.reload()
    } catch (err) {
      alert('Failed to download paper: ' + (err.response?.data?.detail || err.message))
    } finally {
      setDownloading({ ...downloading, [paper.paper_id]: false })
    }
  }

  const formatAuthors = (authors) => {
    if (!authors || authors.length === 0) return 'Unknown authors'
    if (authors.length <= 3) return authors.join(', ')
    return `${authors.slice(0, 3).join(', ')}, et al.`
  }

  const truncateText = (text, maxLength = 200) => {
    if (!text) return ''
    if (text.length <= maxLength) return text
    return text.substring(0, maxLength) + '...'
  }

  return (
    <div className="academic-search">
      <div className="card">
        <h2 className="card-title">
          <BookOpen size={24} />
          Search Academic Papers
        </h2>
        <p className="search-description">
          Search across arXiv and Semantic Scholar to find research papers from the internet
        </p>

        <div className="search-input-container">
          <div className="search-input-wrapper">
            <Search size={20} className="search-icon" />
            <input
              type="text"
              className="input search-input"
              placeholder="Enter keywords, paper title, or research topic..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyPress={handleKeyPress}
            />
          </div>
          <button
            className="button search-button"
            onClick={handleSearch}
            disabled={!query.trim() || searching}
          >
            {searching ? 'Searching...' : 'Search Papers'}
          </button>
        </div>

        {error && <div className="error">{error}</div>}

        {results && (
          <div className="search-results">
            <div className="results-header">
              <h3>
                Found {results.total_results} papers
                {results.sources_searched && (
                  <span className="sources-badge">
                    from {results.sources_searched.join(' & ')}
                  </span>
                )}
              </h3>
            </div>

            <div className="results-stats">
              {Object.entries(results.results || {}).map(([source, papers]) => (
                <div key={source} className="source-stat">
                  <strong>{source.replace('_', ' ').toUpperCase()}:</strong> {papers.length} papers
                </div>
              ))}
            </div>

            <div className="papers-list">
              {results.all_results && results.all_results.length > 0 ? (
                results.all_results.map((paper, idx) => (
                  <div key={`${paper.source}-${paper.paper_id}-${idx}`} className="paper-card">
                    <div className="paper-header">
                      <div className="paper-source-badge">
                        {paper.source === 'arxiv' ? 'arXiv' : 'Semantic Scholar'}
                      </div>
                      {paper.citation_count !== undefined && (
                        <div className="citation-count">
                          {paper.citation_count} citations
                        </div>
                      )}
                    </div>

                    <h4 className="paper-title">{paper.title || 'Untitled'}</h4>

                    <div className="paper-meta">
                      <div className="paper-authors">
                        <strong>Authors:</strong> {formatAuthors(paper.authors)}
                      </div>
                      {(paper.year || paper.published) && (
                        <div className="paper-date">
                          <strong>Published:</strong> {paper.year || paper.published}
                        </div>
                      )}
                      {paper.venue && (
                        <div className="paper-venue">
                          <strong>Venue:</strong> {paper.venue}
                        </div>
                      )}
                    </div>

                    {paper.abstract && (
                      <div className="paper-abstract">
                        <strong>Abstract:</strong>
                        <p>{truncateText(paper.abstract, 300)}</p>
                      </div>
                    )}

                    <div className="paper-actions">
                      {paper.url && (
                        <a
                          href={paper.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="button button-secondary"
                        >
                          View Paper
                        </a>
                      )}
                      {paper.pdf_url && (
                        <button
                          className="button"
                          onClick={() => handleDownload(paper)}
                          disabled={downloading[paper.paper_id]}
                        >
                          <Download size={16} />
                          {downloading[paper.paper_id] ? 'Downloading...' : 'Download PDF'}
                        </button>
                      )}
                    </div>
                  </div>
                ))
              ) : (
                <div className="no-results">
                  <p>No papers found. Try different keywords.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {!results && !searching && (
          <div className="search-hint">
            <p>💡 <strong>Tip:</strong> Search for research topics, paper titles, or keywords</p>
            <p>Examples: "transformer neural networks", "quantum computing", "machine learning"</p>
          </div>
        )}
      </div>
    </div>
  )
}

export default AcademicSearch


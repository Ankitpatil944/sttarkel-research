# Academic Search Feature - Complete Guide

## Overview

The academic search feature allows users to search for research papers across **arXiv** and **Semantic Scholar** simultaneously. When a user enters a search query, the system automatically searches both databases and returns comprehensive results from the internet.

## How It Works

### Backend Implementation

1. **Automatic Dual Search**: When a user searches, the system automatically queries both:
   - **arXiv** - Using their XML API (parsed with BeautifulSoup)
   - **Semantic Scholar** - Using their REST API

2. **Web Scraping**: 
   - **BeautifulSoup4** is used to parse XML responses from arXiv
   - Handles HTML/XML parsing for structured data extraction

3. **Comprehensive Results**:
   - Default limit: **50 papers per source** (100 total results)
   - Results are combined and returned in a unified format
   - Each result includes: title, authors, abstract, PDF URL, citation count, etc.

### API Endpoints

#### GET `/api/academic/search`
Simple GET endpoint for easy searching:
```
GET /api/academic/search?query=machine+learning&limit_per_source=50
```

**Parameters:**
- `query` (required): Search keywords
- `sources` (optional): Comma-separated list (defaults to "arxiv,semantic_scholar")
- `limit_per_source` (optional): Results per source (default: 50)

**Response:**
```json
{
  "query": "machine learning",
  "results": {
    "arxiv": [...],
    "semantic_scholar": [...]
  },
  "all_results": [...],  // Combined list
  "total_results": 100,
  "sources_searched": ["arxiv", "semantic_scholar"]
}
```

#### POST `/api/academic/search`
Same functionality via POST:
```json
{
  "query": "machine learning",
  "sources": ["arxiv", "semantic_scholar"],
  "limit_per_source": 50
}
```

### Frontend Component

**Location**: `frontend/src/components/AcademicSearch.jsx`

**Features:**
- Simple search input
- Real-time search results
- Paper cards with:
  - Title, authors, abstract
  - Publication date and venue
  - Citation count
  - Direct PDF download
  - External link to paper
- Download papers directly to your document library

**Usage:**
1. Navigate to "Search Papers" in the navigation
2. Enter your search query (keywords, paper title, research topic)
3. Click "Search Papers" or press Enter
4. Browse results from both arXiv and Semantic Scholar
5. Download PDFs directly to your documents

## Example Searches

- "transformer neural networks"
- "quantum computing algorithms"
- "machine learning"
- "deep learning"
- "natural language processing"

## Technical Details

### BeautifulSoup Usage

BeautifulSoup is used specifically for:
1. **arXiv XML Parsing**: Parsing the XML response from arXiv API
   ```python
   soup = BeautifulSoup(response.text, 'xml')
   entries = soup.find_all('entry')
   ```

2. **PubMed XML Parsing**: Parsing XML from PubMed E-utilities
   ```python
   soup = BeautifulSoup(fetch_response.text, 'xml')
   articles = soup.find_all('PubmedArticle')
   ```

### Data Sources

1. **Semantic Scholar**:
   - Official REST API
   - Returns JSON directly
   - Rich metadata (citations, references, etc.)

2. **arXiv**:
   - XML-based API
   - Parsed with BeautifulSoup
   - Preprint papers

3. **PubMed** (optional):
   - E-utilities API
   - XML parsed with BeautifulSoup
   - Medical/biological papers

## Download Feature

Users can download papers directly:
- Click "Download PDF" on any paper with available PDF
- Paper is automatically:
  - Downloaded
  - Processed and indexed
  - Added to document library
  - Available for chat and research tools

## Integration Points

The academic search integrates with:
- **Document Management**: Downloaded papers become documents
- **Chat Interface**: Use downloaded papers as context
- **Research Tools**: Generate outlines, compare papers
- **Citation Management**: Extract and format citations

## Performance

- **Async Operations**: All API calls are async for better performance
- **Parallel Searches**: arXiv and Semantic Scholar searched simultaneously
- **Timeout Handling**: 30-second timeout per API call
- **Error Handling**: Graceful degradation if one source fails

## Future Enhancements

Potential improvements:
- [ ] Search result caching
- [ ] Advanced filters (date range, citation count, etc.)
- [ ] Saved searches
- [ ] Search history
- [ ] Paper recommendations
- [ ] Related papers discovery

## Usage Example

```javascript
// Frontend usage
import { academicAPI } from './services/api'

// Search papers
const results = await academicAPI.search('machine learning', 50)
console.log(results.total_results) // Total papers found
console.log(results.all_results)   // Combined list

// Download a paper
const paper = results.all_results[0]
if (paper.pdf_url) {
  await academicAPI.downloadPaper(paper.pdf_url, paper.title)
}
```

## API Rate Limits

- **Semantic Scholar**: No official rate limit, but be respectful
- **arXiv**: No rate limit, but use reasonable delays
- **PubMed**: 3 requests per second recommended

The implementation includes proper error handling and retry logic for robust operation.


"""
Academic database integration service
Integrates with Semantic Scholar, arXiv, and PubMed
Uses BeautifulSoup for web scraping where needed
"""
import httpx
import aiohttp
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import json
from datetime import datetime


class AcademicSearchService:
    """Service for searching academic databases"""
    
    SEMANTIC_SCHOLAR_API = "https://api.semanticscholar.org/graph/v1"
    ARXIV_API = "http://export.arxiv.org/api/query"
    PUBMED_API = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    
    async def search_semantic_scholar(
        self,
        query: str,
        limit: int = 100,  # Increased default limit
        fields: Optional[List[str]] = None
    ) -> List[Dict]:
        """Search Semantic Scholar API"""
        if fields is None:
            fields = [
                "paperId", "title", "abstract", "authors", "year",
                "venue", "citationCount", "referenceCount", "url",
                "openAccessPdf", "publicationDate"
            ]
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.SEMANTIC_SCHOLAR_API}/paper/search",
                    params={
                        "query": query,
                        "limit": limit,
                        "fields": ",".join(fields)
                    },
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()
                
                papers = []
                for paper in data.get("data", []):
                    papers.append({
                        "source": "semantic_scholar",
                        "paper_id": paper.get("paperId"),
                        "title": paper.get("title"),
                        "abstract": paper.get("abstract"),
                        "authors": [author.get("name") for author in paper.get("authors", [])],
                        "year": paper.get("year"),
                        "venue": paper.get("venue"),
                        "citation_count": paper.get("citationCount", 0),
                        "reference_count": paper.get("referenceCount", 0),
                        "url": paper.get("url"),
                        "pdf_url": paper.get("openAccessPdf", {}).get("url") if paper.get("openAccessPdf") else None,
                        "publication_date": paper.get("publicationDate")
                    })
                
                return papers
        except Exception as e:
            raise Exception(f"Semantic Scholar API error: {str(e)}")
    
    async def search_arxiv(
        self,
        query: str,
        max_results: int = 100,  # Increased default limit
        sort_by: str = "relevance"
    ) -> List[Dict]:
        """Search arXiv API"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.ARXIV_API,
                    params={
                        "search_query": query,
                        "start": 0,
                        "max_results": max_results,
                        "sortBy": sort_by
                    },
                    timeout=30.0
                )
                response.raise_for_status()
                
                # Parse XML response
                soup = BeautifulSoup(response.text, 'xml')
                entries = soup.find_all('entry')
                
                papers = []
                for entry in entries:
                    authors = [author.find('name').text for author in entry.find_all('author')]
                    
                    papers.append({
                        "source": "arxiv",
                        "paper_id": entry.find('id').text.split('/')[-1] if entry.find('id') else None,
                        "title": entry.find('title').text.strip() if entry.find('title') else None,
                        "abstract": entry.find('summary').text.strip() if entry.find('summary') else None,
                        "authors": authors,
                        "published": entry.find('published').text if entry.find('published') else None,
                        "updated": entry.find('updated').text if entry.find('updated') else None,
                        "url": entry.find('id').text if entry.find('id') else None,
                        "pdf_url": entry.find('id').text.replace('/abs/', '/pdf/') + '.pdf' if entry.find('id') else None,
                        "categories": [cat.get('term') for cat in entry.find_all('category')],
                        "doi": None  # arXiv doesn't always have DOI
                    })
                
                return papers
        except Exception as e:
            raise Exception(f"arXiv API error: {str(e)}")
    
    async def search_pubmed(
        self,
        query: str,
        max_results: int = 100  # Increased default limit
    ) -> List[Dict]:
        """Search PubMed using E-utilities API"""
        try:
            async with httpx.AsyncClient() as client:
                # Step 1: Search and get IDs
                search_response = await client.get(
                    f"{self.PUBMED_API}/esearch.fcgi",
                    params={
                        "db": "pubmed",
                        "term": query,
                        "retmax": max_results,
                        "retmode": "json"
                    },
                    timeout=30.0
                )
                search_response.raise_for_status()
                search_data = search_response.json()
                pmids = search_data.get("esearchresult", {}).get("idlist", [])
                
                if not pmids:
                    return []
                
                # Step 2: Fetch details
                fetch_response = await client.get(
                    f"{self.PUBMED_API}/efetch.fcgi",
                    params={
                        "db": "pubmed",
                        "id": ",".join(pmids),
                        "retmode": "xml"
                    },
                    timeout=30.0
                )
                fetch_response.raise_for_status()
                
                # Parse XML
                soup = BeautifulSoup(fetch_response.text, 'xml')
                articles = soup.find_all('PubmedArticle')
                
                papers = []
                for article in articles:
                    medline = article.find('MedlineCitation')
                    if not medline:
                        continue
                    
                    article_data = medline.find('Article')
                    if not article_data:
                        continue
                    
                    title = article_data.find('ArticleTitle')
                    abstract = article_data.find('Abstract')
                    authors = article_data.find_all('Author')
                    
                    pmid = medline.find('PMID')
                    pub_date = article_data.find('PubDate')
                    
                    papers.append({
                        "source": "pubmed",
                        "paper_id": pmid.text if pmid else None,
                        "title": title.text if title else None,
                        "abstract": " ".join([text.text for text in abstract.find_all('AbstractText')]) if abstract else None,
                        "authors": [
                            f"{author.find('LastName').text if author.find('LastName') else ''}, "
                            f"{author.find('ForeName').text if author.find('ForeName') else ''}"
                            for author in authors
                        ],
                        "published": f"{pub_date.find('Year').text if pub_date and pub_date.find('Year') else ''}-"
                                   f"{pub_date.find('Month').text if pub_date and pub_date.find('Month') else ''}-"
                                   f"{pub_date.find('Day').text if pub_date and pub_date.find('Day') else ''}",
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid.text}" if pmid else None,
                        "pdf_url": None,
                        "doi": None
                    })
                
                return papers
        except Exception as e:
            raise Exception(f"PubMed API error: {str(e)}")
    
    async def search_all(
        self,
        query: str,
        sources: Optional[List[str]] = None,
        limit_per_source: int = 10
    ) -> Dict[str, List[Dict]]:
        """Search across all academic databases"""
        if sources is None:
            sources = ["semantic_scholar", "arxiv", "pubmed"]
        
        results = {}
        
        if "semantic_scholar" in sources:
            try:
                results["semantic_scholar"] = await self.search_semantic_scholar(query, limit_per_source)
            except Exception as e:
                results["semantic_scholar"] = []
                print(f"Semantic Scholar error: {e}")
        
        if "arxiv" in sources:
            try:
                results["arxiv"] = await self.search_arxiv(query, limit_per_source)
            except Exception as e:
                results["arxiv"] = []
                print(f"arXiv error: {e}")
        
        if "pubmed" in sources:
            try:
                results["pubmed"] = await self.search_pubmed(query, limit_per_source)
            except Exception as e:
                results["pubmed"] = []
                print(f"PubMed error: {e}")
        
        return results
    
    async def download_paper_pdf(self, pdf_url: str) -> bytes:
        """Download PDF from URL"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(pdf_url, timeout=60.0, follow_redirects=True)
                response.raise_for_status()
                return response.content
        except Exception as e:
            raise Exception(f"Failed to download PDF: {str(e)}")
    
    async def get_paper_details(self, paper_id: str, source: str) -> Dict:
        """Get detailed information about a specific paper"""
        try:
            if source == "semantic_scholar":
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"{self.SEMANTIC_SCHOLAR_API}/paper/{paper_id}",
                        params={
                            "fields": "title,abstract,authors,year,venue,citationCount,referenceCount,url,openAccessPdf,publicationDate,citations,references"
                        },
                        timeout=30.0
                    )
                    response.raise_for_status()
                    return response.json()
            elif source == "arxiv":
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        self.ARXIV_API,
                        params={"id_list": paper_id},
                        timeout=30.0
                    )
                    response.raise_for_status()
                    soup = BeautifulSoup(response.text, 'xml')
                    entry = soup.find('entry')
                    if entry:
                        return {
                            "title": entry.find('title').text if entry.find('title') else None,
                            "abstract": entry.find('summary').text if entry.find('summary') else None,
                            "authors": [author.find('name').text for author in entry.find_all('author')],
                            "published": entry.find('published').text if entry.find('published') else None,
                        }
        except Exception as e:
            raise Exception(f"Failed to get paper details: {str(e)}")
        
        return {}


# Singleton instance
academic_search_service = None


def get_academic_search_service() -> AcademicSearchService:
    """Get or create academic search service instance"""
    global academic_search_service
    if academic_search_service is None:
        academic_search_service = AcademicSearchService()
    return academic_search_service


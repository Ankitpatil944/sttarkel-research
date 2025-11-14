"""
Academic database search endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import uuid

from app.services.academic_search import get_academic_search_service
from app.services.document_processor import DocumentProcessor
from app.core.database import get_db

router = APIRouter()
processor = DocumentProcessor()


class AcademicSearchRequest(BaseModel):
    query: str
    sources: Optional[List[str]] = None
    limit_per_source: int = 50  # Increased default to get more results


class PaperDownloadRequest(BaseModel):
    pdf_url: str
    filename: Optional[str] = None


@router.post("/search")
async def search_academic_databases(request: AcademicSearchRequest):
    """Search across academic databases - defaults to arXiv and Semantic Scholar"""
    try:
        service = get_academic_search_service()
        # Default to arXiv and Semantic Scholar if no sources specified
        sources = request.sources if request.sources else ["arxiv", "semantic_scholar"]
        results = await service.search_all(
            query=request.query,
            sources=sources,
            limit_per_source=request.limit_per_source
        )
        
        # Combine all results into a single list
        all_results = []
        for source, papers in results.items():
            all_results.extend(papers)
        
        return {
            "query": request.query,
            "results": results,
            "all_results": all_results,  # Combined list for easier frontend use
            "total_results": sum(len(papers) for papers in results.values()),
            "sources_searched": sources
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search")
async def search_academic_databases_get(
    query: str,
    sources: Optional[str] = None,
    limit_per_source: int = 50
):
    """GET endpoint for easy search - searches arXiv and Semantic Scholar by default"""
    try:
        service = get_academic_search_service()
        # Parse sources from query string
        source_list = None
        if sources:
            source_list = [s.strip() for s in sources.split(",")]
        else:
            # Default to arXiv and Semantic Scholar
            source_list = ["arxiv", "semantic_scholar"]
        
        results = await service.search_all(
            query=query,
            sources=source_list,
            limit_per_source=limit_per_source
        )
        
        # Combine all results into a single list
        all_results = []
        for source, papers in results.items():
            all_results.extend(papers)
        
        return {
            "query": query,
            "results": results,
            "all_results": all_results,
            "total_results": sum(len(papers) for papers in results.values()),
            "sources_searched": source_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search/semantic-scholar")
async def search_semantic_scholar(query: str, limit: int = 10):
    """Search Semantic Scholar"""
    try:
        service = get_academic_search_service()
        results = await service.search_semantic_scholar(query, limit)
        return {"source": "semantic_scholar", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search/arxiv")
async def search_arxiv(query: str, max_results: int = 10):
    """Search arXiv"""
    try:
        service = get_academic_search_service()
        results = await service.search_arxiv(query, max_results)
        return {"source": "arxiv", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search/pubmed")
async def search_pubmed(query: str, max_results: int = 10):
    """Search PubMed"""
    try:
        service = get_academic_search_service()
        results = await service.search_pubmed(query, max_results)
        return {"source": "pubmed", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/download")
async def download_paper(request: PaperDownloadRequest):
    """Download paper PDF and add to documents"""
    try:
        service = get_academic_search_service()
        pdf_content = await service.download_paper_pdf(request.pdf_url)
        
        # Save file
        import os
        from app.core.config import settings
        from aiofiles import open as aio_open
        
        filename = request.filename or f"paper_{uuid.uuid4()}.pdf"
        filepath = os.path.join(settings.UPLOAD_DIR, filename)
        
        async with aio_open(filepath, 'wb') as f:
            await f.write(pdf_content)
        
        # Process and add to database
        content = await processor.extract_text(filepath, "pdf")
        
        from app.core.gemini_service import get_gemini_service
        gemini = get_gemini_service()
        summary = await gemini.summarize_document(content, max_length=300)
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO documents (filename, filepath, file_type, file_size, metadata, content_summary)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            filename,
            filepath,
            "pdf",
            len(pdf_content),
            '{"source": "academic_download"}',
            summary
        ))
        doc_id = cursor.lastrowid
        db.commit()
        db.close()
        
        return {
            "id": doc_id,
            "filename": filename,
            "message": "Paper downloaded and added to documents"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/paper/{source}/{paper_id}")
async def get_paper_details(source: str, paper_id: str):
    """Get detailed information about a paper"""
    try:
        service = get_academic_search_service()
        details = await service.get_paper_details(paper_id, source)
        return {"source": source, "paper_id": paper_id, "details": details}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


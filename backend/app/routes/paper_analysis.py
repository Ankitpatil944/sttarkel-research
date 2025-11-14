"""
Paper analysis endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.paper_analysis import get_paper_analysis_service

router = APIRouter()


class ResearchGapsRequest(BaseModel):
    paper_content: str
    related_papers: Optional[List[str]] = None


class KeywordsRequest(BaseModel):
    paper_content: str
    max_keywords: int = 10


class AbstractRequest(BaseModel):
    paper_content: str
    max_length: int = 250


class RelatedPapersRequest(BaseModel):
    paper_content: str
    max_results: int = 10


@router.post("/research-gaps")
async def identify_research_gaps(request: ResearchGapsRequest):
    """Identify research gaps in a paper"""
    try:
        service = get_paper_analysis_service()
        result = await service.identify_research_gaps(
            paper_content=request.paper_content,
            related_papers=request.related_papers
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/extract-keywords")
async def extract_keywords(request: KeywordsRequest):
    """Extract keywords from paper"""
    try:
        service = get_paper_analysis_service()
        keywords = await service.extract_keywords(
            paper_content=request.paper_content,
            max_keywords=request.max_keywords
        )
        return {"keywords": keywords}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Keyword extraction failed: {str(e)}")


@router.post("/generate-abstract")
async def generate_abstract(request: AbstractRequest):
    """Generate abstract from paper content"""
    try:
        service = get_paper_analysis_service()
        result = await service.generate_abstract(
            paper_content=request.paper_content,
            max_length=request.max_length
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Abstract generation failed: {str(e)}")


@router.post("/related-papers")
async def find_related_papers(request: RelatedPapersRequest):
    """Find related papers"""
    try:
        service = get_paper_analysis_service()
        papers = await service.find_related_papers(
            paper_content=request.paper_content,
            max_results=request.max_results
        )
        return {"papers": papers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Related papers search failed: {str(e)}")


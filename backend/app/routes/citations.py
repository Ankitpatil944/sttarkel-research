"""
Citation management endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import json

from app.services.citation_service import get_citation_service
from app.core.database import get_db

router = APIRouter()


class CitationData(BaseModel):
    authors: List[str]
    title: str
    year: Optional[int] = None
    journal: Optional[str] = None
    volume: Optional[str] = None
    pages: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None


class CitationRequest(BaseModel):
    document_id: Optional[int] = None
    citation_data: CitationData
    format_style: str = "apa"  # apa, mla, chicago, ieee


class BibliographyRequest(BaseModel):
    citation_ids: List[int]
    format_style: str = "apa"


@router.post("/")
async def create_citation(request: CitationRequest):
    """Create and format a citation"""
    try:
        citation_service = get_citation_service()
        citation_data = request.citation_data.dict()
        citation_id = await citation_service.save_citation(
            document_id=request.document_id,
            citation_data=citation_data,
            format_style=request.format_style
        )
        
        return {
            "id": citation_id,
            "message": "Citation created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def list_citations(
    document_id: Optional[int] = None,
    format_style: Optional[str] = None
):
    """List citations"""
    try:
        citation_service = get_citation_service()
        citations = await citation_service.get_citations(
            document_id=document_id,
            format_style=format_style
        )
        return {"citations": citations}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/format")
async def format_citation(citation_data: Dict, format_style: str = "apa"):
    """Format a citation without saving"""
    try:
        citation_service = get_citation_service()
        formatted = citation_service.format_citation(citation_data, format_style)
        return {"formatted_citation": formatted, "style": format_style}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bibliography")
async def export_bibliography(request: BibliographyRequest):
    """Export bibliography"""
    try:
        citation_service = get_citation_service()
        bibliography = await citation_service.export_bibliography(
            citation_ids=request.citation_ids,
            format_style=request.format_style
        )
        return {
            "bibliography": bibliography,
            "format": request.format_style,
            "count": len(request.citation_ids)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ExtractCitationsRequest(BaseModel):
    text: str


class ValidateCitationRequest(BaseModel):
    citation_data: Dict


class CitationNetworkRequest(BaseModel):
    citation_ids: List[int]


class AutoBibliographyRequest(BaseModel):
    document_ids: Optional[List[int]] = None
    format_style: str = "apa"


@router.post("/extract")
async def extract_citations(request: ExtractCitationsRequest):
    """Extract citations from text"""
    try:
        citation_service = get_citation_service()
        citations = await citation_service.extract_citations_from_text(request.text)
        return {"citations": citations, "count": len(citations)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Citation extraction failed: {str(e)}")


@router.post("/validate")
async def validate_citation(request: ValidateCitationRequest):
    """Validate citation data"""
    try:
        citation_service = get_citation_service()
        result = await citation_service.validate_citation(request.citation_data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.post("/network")
async def build_citation_network(request: CitationNetworkRequest):
    """Build citation network visualization"""
    try:
        citation_service = get_citation_service()
        network = await citation_service.build_citation_network(request.citation_ids)
        return network
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Network building failed: {str(e)}")


@router.post("/auto-bibliography")
async def auto_generate_bibliography(request: AutoBibliographyRequest):
    """Auto-generate bibliography from documents"""
    try:
        citation_service = get_citation_service()
        bibliography = await citation_service.auto_generate_bibliography(
            document_ids=request.document_ids,
            format_style=request.format_style
        )
        return {
            "bibliography": bibliography,
            "format": request.format_style
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bibliography generation failed: {str(e)}")


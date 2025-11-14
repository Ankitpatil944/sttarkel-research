"""
Plagiarism checker endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.plagiarism_checker import get_plagiarism_checker

router = APIRouter()


class PlagiarismCheckRequest(BaseModel):
    text: str
    document_ids: Optional[List[int]] = None
    threshold: float = 0.7


class ExternalCheckRequest(BaseModel):
    text: str
    sources: Optional[List[str]] = None


@router.post("/check")
async def check_plagiarism(request: PlagiarismCheckRequest):
    """Check text similarity against uploaded documents"""
    try:
        checker = get_plagiarism_checker()
        result = await checker.check_similarity(
            text=request.text,
            document_ids=request.document_ids,
            threshold=request.threshold
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Plagiarism check failed: {str(e)}")


@router.post("/check-external")
async def check_external_sources(request: ExternalCheckRequest):
    """Check text against external sources"""
    try:
        checker = get_plagiarism_checker()
        result = await checker.check_against_external_sources(
            text=request.text,
            sources=request.sources
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"External check failed: {str(e)}")


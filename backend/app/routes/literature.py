"""
Literature Review Generator endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.literature_review import get_literature_review_generator

router = APIRouter()


class LiteratureReviewRequest(BaseModel):
    document_ids: List[int]
    topic: str
    focus_areas: Optional[List[str]] = None
    structure: str = "standard"  # standard, chronological, thematic


@router.post("/generate")
async def generate_literature_review(request: LiteratureReviewRequest):
    """Generate automated literature review"""
    try:
        generator = get_literature_review_generator()
        result = await generator.generate_literature_review(
            document_ids=request.document_ids,
            topic=request.topic,
            focus_areas=request.focus_areas,
            structure=request.structure
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


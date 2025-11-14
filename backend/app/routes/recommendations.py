"""
Research Paper Recommendations endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.recommendation_engine import get_recommendation_engine

router = APIRouter()


class PersonalizedFeedRequest(BaseModel):
    tags: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    limit: int = 20


class RelatedResearchRequest(BaseModel):
    document_ids: List[int]
    limit: int = 10


@router.get("/similar/{document_id}")
async def find_similar_papers(document_id: int, limit: int = 10, search_external: bool = True):
    """Find papers similar to a document"""
    try:
        engine = get_recommendation_engine()
        result = await engine.find_similar_papers(
            document_id=document_id,
            limit=limit,
            search_external=search_external
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/personalized-feed")
async def get_personalized_feed(request: PersonalizedFeedRequest):
    """Get personalized paper feed"""
    try:
        engine = get_recommendation_engine()
        feed = await engine.get_personalized_feed(
            user_tags=request.tags,
            user_keywords=request.keywords,
            limit=request.limit
        )
        return {"feed": feed, "count": len(feed)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trending")
async def get_trending_papers(field: Optional[str] = None, limit: int = 10):
    """Get trending papers in a field"""
    try:
        engine = get_recommendation_engine()
        trending = await engine.get_trending_papers(field=field, limit=limit)
        return {"trending_papers": trending, "field": field or "general"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/discover-related")
async def discover_related_research(request: RelatedResearchRequest):
    """Discover related research based on multiple documents"""
    try:
        engine = get_recommendation_engine()
        related = await engine.discover_related_research(
            document_ids=request.document_ids,
            limit=request.limit
        )
        return {"related_research": related, "count": len(related)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


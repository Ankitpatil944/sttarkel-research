"""
Full-text search endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.search_service import get_search_service

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    limit: int = 20
    file_types: Optional[List[str]] = None


@router.post("/")
async def search_documents(request: SearchRequest):
    """Full-text search across documents"""
    try:
        service = get_search_service()
        results = await service.search(
            query=request.query,
            limit=request.limit,
            file_types=request.file_types
        )
        
        return {
            "query": request.query,
            "results": results,
            "count": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reindex")
async def reindex_all_documents():
    """Reindex all documents for search"""
    try:
        service = get_search_service()
        await service.reindex_all()
        return {"message": "All documents reindexed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


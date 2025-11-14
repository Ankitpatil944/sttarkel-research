"""
Smart Tagging endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.smart_tagging import get_smart_tagging_service
from app.services.document_processor import DocumentProcessor
from app.core.database import get_db

router = APIRouter()
processor = DocumentProcessor()


class AutoTagRequest(BaseModel):
    document_id: int


@router.post("/auto-tag")
async def auto_tag_document(request: AutoTagRequest):
    """Automatically tag a document"""
    try:
        service = get_smart_tagging_service()
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("SELECT filepath, file_type, filename FROM documents WHERE id = ?", (request.document_id,))
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        filepath, file_type, filename = row
        content = await processor.extract_text(filepath, file_type)
        
        tags_data = await service.auto_tag_document(
            document_id=request.document_id,
            content=content[:5000],  # Limit for processing
            filename=filename
        )
        
        db.close()
        return tags_data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract-keywords")
async def extract_keywords(document_id: int, max_keywords: int = 15):
    """Extract keywords from document"""
    try:
        service = get_smart_tagging_service()
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        filepath, file_type = row
        content = await processor.extract_text(filepath, file_type)
        
        keywords = await service.extract_keywords(content, max_keywords)
        db.close()
        
        return {"document_id": document_id, "keywords": keywords}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/categorize")
async def categorize_document(document_id: int):
    """Categorize document into research area"""
    try:
        service = get_smart_tagging_service()
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("SELECT filepath, file_type, filename FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        filepath, file_type, filename = row
        content = await processor.extract_text(filepath, file_type)
        
        category_data = await service.categorize_document(content[:3000], filename)
        db.close()
        
        return {"document_id": document_id, **category_data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/organize")
async def organize_documents(document_ids: Optional[str] = None):
    """Organize documents into smart folders"""
    try:
        service = get_smart_tagging_service()
        
        doc_ids = None
        if document_ids:
            doc_ids = [int(id) for id in document_ids.split(",")]
        
        result = await service.organize_documents(doc_ids)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/related/{document_id}")
async def get_related_documents(document_id: int, limit: int = 5):
    """Get related documents based on tags"""
    try:
        service = get_smart_tagging_service()
        related = await service.suggest_related_documents(document_id, limit)
        return {"document_id": document_id, "related_documents": related}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


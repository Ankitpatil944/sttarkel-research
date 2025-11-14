"""
Research-specific endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.core.database import get_db
from app.services.document_processor import DocumentProcessor
from app.core.gemini_service import get_gemini_service

router = APIRouter()
processor = DocumentProcessor()


class ResearchQuestion(BaseModel):
    question: str
    document_ids: Optional[List[int]] = None


class ResearchOutline(BaseModel):
    topic: str
    document_ids: Optional[List[int]] = None


class DocumentComparison(BaseModel):
    document_ids: List[int]


@router.post("/ask")
async def ask_research_question(request: ResearchQuestion):
    """Answer a research question using document context"""
    try:
        gemini = get_gemini_service()
        document_context = []
        
        if request.document_ids:
            db = get_db()
            cursor = db.cursor()
            for doc_id in request.document_ids:
                cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (doc_id,))
                row = cursor.fetchone()
                if row:
                    filepath, file_type = row
                    content = await processor.extract_text(filepath, file_type)
                    document_context.append(content)
            db.close()
        
        answer = await gemini.answer_question(
            question=request.question,
            document_context=document_context if document_context else None
        )
        
        return {
            "question": request.question,
            "answer": answer,
            "sources_used": request.document_ids or []
        }
    except Exception as e:
        error_msg = str(e)
        # Check for rate limit errors (429)
        if "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
            raise HTTPException(
                status_code=429,
                detail="API rate limit exceeded. Please wait a moment and try again. You may need to upgrade your Gemini API plan for higher limits."
            )
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/outline")
async def generate_research_outline(request: ResearchOutline):
    """Generate a research paper outline"""
    try:
        gemini = get_gemini_service()
        document_context = []
        
        if request.document_ids:
            db = get_db()
            cursor = db.cursor()
            for doc_id in request.document_ids:
                cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (doc_id,))
                row = cursor.fetchone()
                if row:
                    filepath, file_type = row
                    content = await processor.extract_text(filepath, file_type)
                    document_context.append(content)
            db.close()
        
        outline = await gemini.generate_research_outline(
            topic=request.topic,
            document_context=document_context if document_context else None
        )
        
        return {
            "topic": request.topic,
            "outline": outline,
            "sources_used": request.document_ids or []
        }
    except Exception as e:
        error_msg = str(e)
        # Check for rate limit errors (429)
        if "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
            raise HTTPException(
                status_code=429,
                detail="API rate limit exceeded. Please wait a moment and try again. You may need to upgrade your Gemini API plan for higher limits."
            )
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare")
async def compare_documents(request: DocumentComparison):
    """Compare multiple documents"""
    try:
        if len(request.document_ids) < 2:
            raise HTTPException(
                status_code=400,
                detail="At least 2 documents are required for comparison"
            )
        
        gemini = get_gemini_service()
        documents = []
        
        db = get_db()
        cursor = db.cursor()
        for doc_id in request.document_ids:
            cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (doc_id,))
            row = cursor.fetchone()
            if row:
                filepath, file_type = row
                content = await processor.extract_text(filepath, file_type)
                documents.append(content)
        db.close()
        
        if len(documents) != len(request.document_ids):
            raise HTTPException(
                status_code=404,
                detail="One or more documents not found"
            )
        
        comparison = await gemini.compare_documents(documents)
        
        return {
            "document_ids": request.document_ids,
            "comparison": comparison
        }
    except HTTPException:
        raise
    except Exception as e:
        error_msg = str(e)
        # Check for rate limit errors (429)
        if "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
            raise HTTPException(
                status_code=429,
                detail="API rate limit exceeded. Please wait a moment and try again. You may need to upgrade your Gemini API plan for higher limits."
            )
        raise HTTPException(status_code=500, detail=str(e))


"""
Research paper template endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from app.services.template_service import get_template_service
from app.services.document_processor import DocumentProcessor
from app.core.database import get_db

router = APIRouter()
processor = DocumentProcessor()


class TemplateRequest(BaseModel):
    template_type: str = "standard"
    topic: Optional[str] = None
    document_ids: Optional[List[int]] = None


class SectionRequest(BaseModel):
    section: str
    topic: str
    document_ids: Optional[List[int]] = None
    previous_sections: Optional[List[str]] = None


@router.get("/types")
async def get_template_types():
    """Get available template types"""
    service = get_template_service()
    return {"templates": service.get_available_templates()}


@router.get("/{template_type}")
async def get_template_structure(template_type: str):
    """Get structure of a template type"""
    try:
        service = get_template_service()
        structure = service.get_template_structure(template_type)
        return {"template_type": template_type, "structure": structure}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/generate")
async def generate_template(request: TemplateRequest):
    """Generate a research paper template"""
    try:
        service = get_template_service()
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
        
        template = await service.generate_template(
            template_type=request.template_type,
            topic=request.topic,
            document_context=document_context if document_context else None
        )
        
        return template
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/section")
async def generate_section(request: SectionRequest):
    """Generate content for a specific section"""
    try:
        service = get_template_service()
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
        
        content = await service.generate_section_content(
            section=request.section,
            topic=request.topic,
            document_context=document_context if document_context else None,
            previous_sections=request.previous_sections
        )
        
        return {
            "section": request.section,
            "topic": request.topic,
            "content": content
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


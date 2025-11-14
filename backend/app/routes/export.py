"""
Export endpoints for research papers
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Dict, Optional

from app.services.export_service import get_export_service

router = APIRouter()


class ExportRequest(BaseModel):
    title: str
    author: str
    sections: Dict[str, str]  # section_name: content
    metadata: Optional[Dict] = None
    format: str  # "word", "pdf", "latex"


@router.post("/paper")
async def export_paper(request: ExportRequest):
    """Export research paper to Word, PDF, or LaTeX"""
    try:
        export_service = get_export_service()
        
        if request.format.lower() == "word":
            file_buffer = export_service.export_to_word(
                title=request.title,
                author=request.author,
                sections=request.sections,
                metadata=request.metadata
            )
            filename = f"{request.title.replace(' ', '_')}.docx"
            return StreamingResponse(
                file_buffer,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
        
        elif request.format.lower() == "pdf":
            try:
                file_buffer = export_service.export_to_pdf(
                    title=request.title,
                    author=request.author,
                    sections=request.sections,
                    metadata=request.metadata
                )
                filename = f"{request.title.replace(' ', '_')}.pdf"
                return StreamingResponse(
                    file_buffer,
                    media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={filename}"}
                )
            except ImportError:
                raise HTTPException(
                    status_code=500,
                    detail="PDF export requires reportlab. Install it with: pip install reportlab"
                )
        
        elif request.format.lower() == "latex":
            latex_content = export_service.export_to_latex(
                title=request.title,
                author=request.author,
                sections=request.sections,
                metadata=request.metadata
            )
            filename = f"{request.title.replace(' ', '_')}.tex"
            return StreamingResponse(
                iter([latex_content]),
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename={filename}"}
            )
        
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported format: {request.format}")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

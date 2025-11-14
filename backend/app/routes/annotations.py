"""
Document annotations and highlights endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import json

from app.core.database import get_db

router = APIRouter()


class AnnotationRequest(BaseModel):
    document_id: int
    annotation_type: str  # "highlight" or "note"
    content: str
    start_position: Optional[int] = None
    end_position: Optional[int] = None
    highlight_text: Optional[str] = None
    note_text: Optional[str] = None


class AnnotationUpdate(BaseModel):
    content: Optional[str] = None
    note_text: Optional[str] = None


@router.post("/")
async def create_annotation(request: AnnotationRequest):
    """Create an annotation or highlight"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Verify document exists
        cursor.execute("SELECT id FROM documents WHERE id = ?", (request.document_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Document not found")
        
        cursor.execute("""
            INSERT INTO annotations (
                document_id, annotation_type, content,
                start_position, end_position, highlight_text, note_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            request.document_id,
            request.annotation_type,
            request.content,
            request.start_position,
            request.end_position,
            request.highlight_text,
            request.note_text
        ))
        
        annotation_id = cursor.lastrowid
        db.commit()
        db.close()
        
        return {
            "id": annotation_id,
            "message": "Annotation created successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/document/{document_id}")
async def get_document_annotations(document_id: int):
    """Get all annotations for a document"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("""
            SELECT id, annotation_type, content, start_position, end_position,
                   highlight_text, note_text, created_at
            FROM annotations
            WHERE document_id = ?
            ORDER BY created_at DESC
        """, (document_id,))
        
        rows = cursor.fetchall()
        db.close()
        
        annotations = []
        for row in rows:
            annotations.append({
                "id": row[0],
                "type": row[1],
                "content": row[2],
                "start_position": row[3],
                "end_position": row[4],
                "highlight_text": row[5],
                "note_text": row[6],
                "created_at": row[7]
            })
        
        return {"document_id": document_id, "annotations": annotations}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{annotation_id}")
async def update_annotation(annotation_id: int, update: AnnotationUpdate):
    """Update an annotation"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        updates = []
        params = []
        
        if update.content is not None:
            updates.append("content = ?")
            params.append(update.content)
        
        if update.note_text is not None:
            updates.append("note_text = ?")
            params.append(update.note_text)
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        params.append(annotation_id)
        
        cursor.execute(f"""
            UPDATE annotations
            SET {', '.join(updates)}
            WHERE id = ?
        """, params)
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Annotation not found")
        
        db.commit()
        db.close()
        
        return {"message": "Annotation updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{annotation_id}")
async def delete_annotation(annotation_id: int):
    """Delete an annotation"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("DELETE FROM annotations WHERE id = ?", (annotation_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Annotation not found")
        
        db.commit()
        db.close()
        
        return {"message": "Annotation deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


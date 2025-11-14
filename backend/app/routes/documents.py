"""
Document management endpoints
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from typing import List, Optional
import os
import uuid
from datetime import datetime
import json
import aiofiles

from app.core.database import get_db
from app.services.document_processor import DocumentProcessor
from app.core.gemini_service import get_gemini_service
from app.core.config import settings

router = APIRouter()
processor = DocumentProcessor()


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a document"""
    try:
        # Validate file type
        file_type = processor.get_file_type(file.filename)
        
        # Validate file size (read content once)
        file_content = await file.read()
        file_size = len(file_content)
        if not processor.validate_file_size(file_size):
            raise HTTPException(
                status_code=413,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE} bytes"
            )
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1]
        unique_filename = f"{file_id}.{file_ext}"
        
        # Save file directly from content
        filepath = os.path.join(settings.UPLOAD_DIR, unique_filename)
        async with aiofiles.open(filepath, 'wb') as f:
            await f.write(file_content)
        
        # Extract text content
        content = await processor.extract_text(filepath, file_type)
        
        # Generate summary using Gemini
        gemini = get_gemini_service()
        summary = await gemini.summarize_document(content, max_length=300)
        
        # Save to database
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO documents (filename, filepath, file_type, file_size, metadata, content_summary)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            file.filename,
            filepath,
            file_type,
            file_size,
            json.dumps({"original_filename": file.filename}),
            summary
        ))
        doc_id = cursor.lastrowid
        db.commit()
        db.close()
        
        # Index document for search
        try:
            from app.services.search_service import get_search_service
            search_service = get_search_service()
            await search_service.index_document(
                doc_id=doc_id,
                filename=file.filename,
                content=content,
                summary=summary,
                file_type=file_type,
                uploaded_at=datetime.now().isoformat()
            )
        except ImportError as e:
            print(f"Warning: Search service not available: {e}")
        except Exception as e:
            print(f"Warning: Failed to index document {doc_id}: {e}")
        
        # Auto-tag document
        try:
            from app.services.smart_tagging import get_smart_tagging_service
            tagging_service = get_smart_tagging_service()
            await tagging_service.auto_tag_document(
                document_id=doc_id,
                content=content[:5000],  # Limit for processing
                filename=file.filename
            )
        except ImportError as e:
            print(f"Warning: Tagging service not available: {e}")
        except Exception as e:
            print(f"Warning: Failed to auto-tag document {doc_id}: {e}")
        
        return {
            "id": doc_id,
            "filename": file.filename,
            "file_type": file_type,
            "file_size": file_size,
            "summary": summary,
            "message": "Document uploaded successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def list_documents():
    """List all uploaded documents"""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT id, filename, file_type, file_size, uploaded_at, content_summary
            FROM documents
            ORDER BY uploaded_at DESC
        """)
        rows = cursor.fetchall()
        db.close()
        
        documents = []
        for row in rows:
            documents.append({
                "id": row[0],
                "filename": row[1],
                "file_type": row[2],
                "file_size": row[3],
                "uploaded_at": row[4],
                "summary": row[5]
            })
        
        return {"documents": documents}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}")
async def get_document(document_id: int):
    """Get document details and content"""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT id, filename, filepath, file_type, file_size, uploaded_at, metadata, content_summary
            FROM documents
            WHERE id = ?
        """, (document_id,))
        row = cursor.fetchone()
        db.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Extract full content
        filepath = row[2]
        file_type = row[3]
        content = await processor.extract_text(filepath, file_type)
        
        return {
            "id": row[0],
            "filename": row[1],
            "file_type": file_type,
            "file_size": row[4],
            "uploaded_at": row[5],
            "metadata": json.loads(row[6]) if row[6] else {},
            "summary": row[7],
            "content": content
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(document_id: int):
    """Delete a document"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Get filepath before deleting
        cursor.execute("SELECT filepath FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        filepath = row[0]
        
        # Delete from database
        cursor.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        db.commit()
        db.close()
        
        # Delete file
        if os.path.exists(filepath):
            os.remove(filepath)
        
        return {"message": "Document deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{document_id}/summarize")
async def summarize_document(document_id: int, max_length: int = 500):
    """Generate a detailed summary of a document"""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        db.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        filepath, file_type = row
        content = await processor.extract_text(filepath, file_type)
        
        gemini = get_gemini_service()
        summary = await gemini.summarize_document(content, max_length=max_length)
        
        return {"summary": summary, "document_id": document_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{document_id}/citations")
async def extract_citations(document_id: int):
    """Extract citations from a document"""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        db.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        
        filepath, file_type = row
        content = await processor.extract_text(filepath, file_type)
        
        gemini = get_gemini_service()
        citations = await gemini.extract_citations(content)
        
        return {"citations": citations, "document_id": document_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


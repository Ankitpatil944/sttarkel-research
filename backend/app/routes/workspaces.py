"""
Collaboration and workspace endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import uuid
import json

from app.core.database import get_db

router = APIRouter()


class WorkspaceRequest(BaseModel):
    name: str
    description: Optional[str] = None
    is_public: bool = False
    owner_id: Optional[str] = None


class WorkspaceDocumentRequest(BaseModel):
    document_ids: List[int]


@router.post("/")
async def create_workspace(request: WorkspaceRequest):
    """Create a new workspace"""
    try:
        workspace_id = str(uuid.uuid4())
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO workspaces (workspace_id, name, description, owner_id, is_public)
            VALUES (?, ?, ?, ?, ?)
        """, (
            workspace_id,
            request.name,
            request.description,
            request.owner_id,
            1 if request.is_public else 0
        ))
        
        db.commit()
        db.close()
        
        return {
            "workspace_id": workspace_id,
            "name": request.name,
            "message": "Workspace created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def list_workspaces(is_public: Optional[bool] = None):
    """List all workspaces"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        if is_public is not None:
            cursor.execute("""
                SELECT workspace_id, name, description, created_at, updated_at, owner_id, is_public
                FROM workspaces
                WHERE is_public = ?
                ORDER BY updated_at DESC
            """, (1 if is_public else 0,))
        else:
            cursor.execute("""
                SELECT workspace_id, name, description, created_at, updated_at, owner_id, is_public
                FROM workspaces
                ORDER BY updated_at DESC
            """)
        
        rows = cursor.fetchall()
        db.close()
        
        workspaces = []
        for row in rows:
            workspaces.append({
                "workspace_id": row[0],
                "name": row[1],
                "description": row[2],
                "created_at": row[3],
                "updated_at": row[4],
                "owner_id": row[5],
                "is_public": bool(row[6])
            })
        
        return {"workspaces": workspaces}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{workspace_id}")
async def get_workspace(workspace_id: str):
    """Get workspace details with documents"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Get workspace info
        cursor.execute("""
            SELECT workspace_id, name, description, created_at, updated_at, owner_id, is_public
            FROM workspaces
            WHERE workspace_id = ?
        """, (workspace_id,))
        
        workspace_row = cursor.fetchone()
        if not workspace_row:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Get documents in workspace
        cursor.execute("""
            SELECT d.id, d.filename, d.file_type, d.uploaded_at, d.content_summary
            FROM documents d
            INNER JOIN workspace_documents wd ON d.id = wd.document_id
            WHERE wd.workspace_id = ?
            ORDER BY wd.added_at DESC
        """, (workspace_id,))
        
        doc_rows = cursor.fetchall()
        db.close()
        
        documents = []
        for row in doc_rows:
            documents.append({
                "id": row[0],
                "filename": row[1],
                "file_type": row[2],
                "uploaded_at": row[3],
                "summary": row[4]
            })
        
        return {
            "workspace_id": workspace_row[0],
            "name": workspace_row[1],
            "description": workspace_row[2],
            "created_at": workspace_row[3],
            "updated_at": workspace_row[4],
            "owner_id": workspace_row[5],
            "is_public": bool(workspace_row[6]),
            "documents": documents
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{workspace_id}/documents")
async def add_documents_to_workspace(workspace_id: str, request: WorkspaceDocumentRequest):
    """Add documents to workspace"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Verify workspace exists
        cursor.execute("SELECT workspace_id FROM workspaces WHERE workspace_id = ?", (workspace_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Add documents
        for doc_id in request.document_ids:
            # Verify document exists
            cursor.execute("SELECT id FROM documents WHERE id = ?", (doc_id,))
            if not cursor.fetchone():
                continue
            
            # Check if already added
            cursor.execute("""
                SELECT id FROM workspace_documents
                WHERE workspace_id = ? AND document_id = ?
            """, (workspace_id, doc_id))
            
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO workspace_documents (workspace_id, document_id)
                    VALUES (?, ?)
                """, (workspace_id, doc_id))
        
        # Update workspace timestamp
        cursor.execute("""
            UPDATE workspaces SET updated_at = CURRENT_TIMESTAMP
            WHERE workspace_id = ?
        """, (workspace_id,))
        
        db.commit()
        db.close()
        
        return {"message": "Documents added to workspace successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{workspace_id}/documents/{document_id}")
async def remove_document_from_workspace(workspace_id: str, document_id: int):
    """Remove document from workspace"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("""
            DELETE FROM workspace_documents
            WHERE workspace_id = ? AND document_id = ?
        """, (workspace_id, document_id))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Document not found in workspace")
        
        db.commit()
        db.close()
        
        return {"message": "Document removed from workspace"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{workspace_id}")
async def delete_workspace(workspace_id: str):
    """Delete a workspace"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Delete workspace documents
        cursor.execute("DELETE FROM workspace_documents WHERE workspace_id = ?", (workspace_id,))
        
        # Delete workspace
        cursor.execute("DELETE FROM workspaces WHERE workspace_id = ?", (workspace_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        db.commit()
        db.close()
        
        return {"message": "Workspace deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


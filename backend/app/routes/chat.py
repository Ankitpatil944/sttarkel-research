"""
Chat interface endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import uuid
from datetime import datetime
import json

from app.core.database import get_db
from app.services.document_processor import DocumentProcessor
from app.core.gemini_service import get_gemini_service

router = APIRouter()
processor = DocumentProcessor()


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    document_ids: Optional[List[int]] = None


class ChatResponse(BaseModel):
    session_id: str
    message: str
    response: str


@router.post("/message")
async def send_chat_message(request: ChatRequest):
    """Send a chat message and get AI response"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Create or get session
        if not request.session_id:
            session_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO chat_sessions (session_id, title, document_ids)
                VALUES (?, ?, ?)
            """, (session_id, request.message[:50], json.dumps(request.document_ids or [])))
        else:
            session_id = request.session_id
            cursor.execute("""
                UPDATE chat_sessions 
                SET updated_at = CURRENT_TIMESTAMP
                WHERE session_id = ?
            """, (session_id,))
        
        # Get document context if provided
        document_context = None
        if request.document_ids:
            contexts = []
            for doc_id in request.document_ids:
                cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (doc_id,))
                row = cursor.fetchone()
                if row:
                    filepath, file_type = row
                    content = await processor.extract_text(filepath, file_type)
                    contexts.append(content)
            if contexts:
                document_context = "\n\n".join(contexts)
        
        # Get conversation history
        cursor.execute("""
            SELECT role, content FROM chat_messages
            WHERE session_id = ?
            ORDER BY timestamp ASC
        """, (session_id,))
        history_rows = cursor.fetchall()
        
        messages = []
        for row in history_rows:
            messages.append({"role": row[0], "content": row[1]})
        
        # Add current user message
        messages.append({"role": "user", "content": request.message})
        
        # Save user message
        cursor.execute("""
            INSERT INTO chat_messages (session_id, role, content)
            VALUES (?, ?, ?)
        """, (session_id, "user", request.message))
        
        # Get AI response
        gemini = get_gemini_service()
        response = await gemini.chat_with_context(
            messages=messages,
            document_context=document_context
        )
        
        # Save assistant message
        cursor.execute("""
            INSERT INTO chat_messages (session_id, role, content)
            VALUES (?, ?, ?)
        """, (session_id, "assistant", response))
        
        db.commit()
        db.close()
        
        return {
            "session_id": session_id,
            "message": request.message,
            "response": response
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
async def list_chat_sessions():
    """List all chat sessions"""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT session_id, title, created_at, updated_at, document_ids
            FROM chat_sessions
            ORDER BY updated_at DESC
        """)
        rows = cursor.fetchall()
        db.close()
        
        sessions = []
        for row in rows:
            sessions.append({
                "session_id": row[0],
                "title": row[1],
                "created_at": row[2],
                "updated_at": row[3],
                "document_ids": json.loads(row[4]) if row[4] else []
            })
        
        return {"sessions": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}")
async def get_chat_session(session_id: str):
    """Get chat session history"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Get session info
        cursor.execute("""
            SELECT session_id, title, created_at, updated_at, document_ids
            FROM chat_sessions
            WHERE session_id = ?
        """, (session_id,))
        session_row = cursor.fetchone()
        
        if not session_row:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Get messages
        cursor.execute("""
            SELECT role, content, timestamp
            FROM chat_messages
            WHERE session_id = ?
            ORDER BY timestamp ASC
        """, (session_id,))
        message_rows = cursor.fetchall()
        db.close()
        
        messages = []
        for row in message_rows:
            messages.append({
                "role": row[0],
                "content": row[1],
                "timestamp": row[2]
            })
        
        return {
            "session_id": session_row[0],
            "title": session_row[1],
            "created_at": session_row[2],
            "updated_at": session_row[3],
            "document_ids": json.loads(session_row[4]) if session_row[4] else [],
            "messages": messages
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_chat_session(session_id: str):
    """Delete a chat session"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Delete messages first
        cursor.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        
        # Delete session
        cursor.execute("DELETE FROM chat_sessions WHERE session_id = ?", (session_id,))
        
        db.commit()
        db.close()
        
        return {"message": "Session deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


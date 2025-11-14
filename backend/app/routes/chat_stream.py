"""
Streaming chat endpoints
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
import uuid
import json
import asyncio

from app.core.database import get_db
from app.services.document_processor import DocumentProcessor
from app.core.gemini_service import get_gemini_service

router = APIRouter()
processor = DocumentProcessor()


class ChatStreamRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    document_ids: Optional[List[int]] = None


async def generate_stream_response(
    prompt: str,
    context: Optional[str],
    system_instruction: str
):
    """Generate streaming response"""
    gemini = get_gemini_service()
    
    full_prompt = prompt
    if context:
        full_prompt = f"Context:\n{context}\n\nQuestion: {prompt}"
    
    if system_instruction:
        full_prompt = f"{system_instruction}\n\n{full_prompt}"
    
    try:
        # Use the streaming method from gemini service
        async for chunk in gemini.generate_stream(
            prompt=prompt,
            context=context,
            system_instruction=system_instruction
        ):
            yield f"data: {json.dumps({'content': chunk, 'done': False})}\n\n"
        
        yield f"data: {json.dumps({'content': '', 'done': True})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"


@router.post("/stream")
async def stream_chat_message(request: ChatStreamRequest):
    """Stream chat response in real-time"""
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
        
        # Get document context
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
        db.commit()
        
        # Build conversation context
        conversation = ""
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            conversation += f"{role.capitalize()}: {content}\n\n"
        
        prompt = f"""Continue the following conversation. Use the provided document context to inform your responses.

Document Context:
{document_context if document_context else "No document context provided."}

Conversation:
{conversation}
"""
        
        system_instruction = """You are a helpful research assistant. Answer questions based on the provided context and conversation history.
Be concise but thorough. If you don't know something, say so."""
        
        # Collect full response for saving
        full_response = ""
        
        async def stream_with_save():
            nonlocal full_response
            async for chunk_data in generate_stream_response(prompt, document_context, system_instruction):
                # Parse and accumulate
                if chunk_data.startswith("data: "):
                    try:
                        data = json.loads(chunk_data[6:])
                        if "content" in data:
                            full_response += data["content"]
                        yield chunk_data
                    except:
                        yield chunk_data
                else:
                    yield chunk_data
            
            # Save assistant message after streaming completes
            cursor.execute("""
                INSERT INTO chat_messages (session_id, role, content)
                VALUES (?, ?, ?)
            """, (session_id, "assistant", full_response))
            db.commit()
            db.close()
        
        return StreamingResponse(
            stream_with_save(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


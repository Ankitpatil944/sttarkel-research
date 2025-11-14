"""
AI Writing Assistant endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict

from app.services.writing_assistant import get_writing_assistant
from app.services.document_processor import DocumentProcessor
from app.core.database import get_db

router = APIRouter()
processor = DocumentProcessor()


class SectionGenerationRequest(BaseModel):
    section_type: str  # introduction, methods, results, discussion, abstract, conclusion
    topic: str
    document_ids: Optional[List[int]] = None
    previous_sections: Optional[List[str]] = None
    requirements: Optional[Dict] = None


class GrammarCheckRequest(BaseModel):
    text: str
    style: str = "academic"


class TextImprovementRequest(BaseModel):
    text: str
    focus: Optional[str] = None  # clarity, conciseness, academic_tone, flow, grammar


@router.post("/generate-section")
async def generate_section(request: SectionGenerationRequest):
    """Generate a research paper section"""
    try:
        assistant = get_writing_assistant()
        
        context = None
        if request.document_ids:
            db = get_db()
            cursor = db.cursor()
            contexts = []
            for doc_id in request.document_ids:
                cursor.execute("SELECT filepath, file_type FROM documents WHERE id = ?", (doc_id,))
                row = cursor.fetchone()
                if row:
                    filepath, file_type = row
                    content = await processor.extract_text(filepath, file_type)
                    contexts.append(content[:2000])  # Limit context
            db.close()
            if contexts:
                context = "\n\n".join(contexts)
        
        result = await assistant.generate_section(
            section_type=request.section_type,
            topic=request.topic,
            context=context,
            previous_sections=request.previous_sections,
            requirements=request.requirements
        )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check-grammar")
async def check_grammar(request: GrammarCheckRequest):
    """Check grammar and style of text"""
    try:
        assistant = get_writing_assistant()
        result = await assistant.check_grammar_and_style(
            text=request.text,
            style=request.style
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/improve-text")
async def improve_text(request: TextImprovementRequest):
    """Improve text based on focus area"""
    try:
        assistant = get_writing_assistant()
        result = await assistant.improve_text(
            text=request.text,
            focus=request.focus
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suggestions")
async def get_writing_suggestions(text: str, context: Optional[str] = None):
    """Get real-time writing suggestions"""
    try:
        assistant = get_writing_assistant()
        suggestions = await assistant.provide_writing_suggestions(
            text=text,
            context=context
        )
        return {"suggestions": suggestions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class WordCountRequest(BaseModel):
    text: str


class ToneAnalysisRequest(BaseModel):
    text: str


class ContextAwareSuggestionsRequest(BaseModel):
    text: str
    context: Optional[str] = None
    section_type: Optional[str] = None


@router.post("/word-count")
async def get_word_count_stats(request: WordCountRequest):
    """Get word count and readability statistics"""
    try:
        assistant = get_writing_assistant()
        stats = assistant.get_word_count_statistics(request.text)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-tone")
async def analyze_tone(request: ToneAnalysisRequest):
    """Analyze tone and formality level"""
    try:
        assistant = get_writing_assistant()
        result = await assistant.analyze_tone(request.text)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/context-aware-suggestions")
async def get_context_aware_suggestions(request: ContextAwareSuggestionsRequest):
    """Get context-aware writing suggestions"""
    try:
        assistant = get_writing_assistant()
        suggestions = await assistant.provide_context_aware_suggestions(
            text=request.text,
            context=request.context,
            section_type=request.section_type
        )
        return {"suggestions": suggestions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


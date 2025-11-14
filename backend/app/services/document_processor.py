"""
Document processing service
Handles file uploads, parsing, and content extraction
"""
import os
import asyncio
import aiofiles
from typing import Optional, Dict
import PyPDF2
from docx import Document
import markdown
from app.core.config import settings


class DocumentProcessor:
    """Service for processing uploaded documents"""
    
    @staticmethod
    async def save_uploaded_file(file, filename: str) -> str:
        """Save uploaded file to disk"""
        filepath = os.path.join(settings.UPLOAD_DIR, filename)
        async with aiofiles.open(filepath, 'wb') as f:
            content = await file.read()
            await f.write(content)
        return filepath
    
    @staticmethod
    async def extract_text(filepath: str, file_type: str) -> str:
        """Extract text content from various file types"""
        try:
            if file_type == "pdf":
                return await asyncio.to_thread(DocumentProcessor._extract_pdf_text, filepath)
            elif file_type == "txt":
                async with aiofiles.open(filepath, 'r', encoding='utf-8') as f:
                    return await f.read()
            elif file_type == "md":
                async with aiofiles.open(filepath, 'r', encoding='utf-8') as f:
                    content = await f.read()
                    # Keep markdown as-is for better context
                    return content
            elif file_type == "docx":
                return await asyncio.to_thread(DocumentProcessor._extract_docx_text, filepath)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
        except Exception as e:
            raise Exception(f"Error extracting text: {str(e)}")
    
    @staticmethod
    def _extract_pdf_text(filepath: str) -> str:
        """Extract text from PDF file"""
        text = ""
        with open(filepath, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text
    
    @staticmethod
    def _extract_docx_text(filepath: str) -> str:
        """Extract text from DOCX file"""
        doc = Document(filepath)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    
    @staticmethod
    def get_file_type(filename: str) -> str:
        """Get file type from filename extension"""
        ext = filename.split('.')[-1].lower()
        if ext in settings.ALLOWED_EXTENSIONS:
            return ext
        raise ValueError(f"File type {ext} not allowed")
    
    @staticmethod
    def validate_file_size(file_size: int) -> bool:
        """Validate file size"""
        return file_size <= settings.MAX_UPLOAD_SIZE


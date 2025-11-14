"""
Gemini 2.5 Flash AI Service
Handles all interactions with Google's Gemini API
"""
import google.generativeai as genai
from typing import List, Dict, Optional, AsyncGenerator
import asyncio
from app.core.config import settings


class GeminiService:
    """Service for interacting with Gemini 2.5 Flash"""
    
    def __init__(self):
        """Initialize Gemini service"""
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set in environment variables")
        
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            generation_config={
                "temperature": settings.TEMPERATURE,
                "max_output_tokens": settings.MAX_TOKENS,
            }
        )
    
    async def generate_text(
        self,
        prompt: str,
        context: Optional[str] = None,
        system_instruction: Optional[str] = None
    ) -> str:
        """Generate text response from Gemini"""
        try:
            full_prompt = prompt
            if context:
                full_prompt = f"Context:\n{context}\n\nQuestion: {prompt}"
            
            if system_instruction:
                full_prompt = f"{system_instruction}\n\n{full_prompt}"
            
            response = await asyncio.to_thread(
                self.model.generate_content,
                full_prompt
            )
            
            return response.text
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")
    
    async def generate_stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        system_instruction: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """Generate streaming text response"""
        try:
            full_prompt = prompt
            if context:
                full_prompt = f"Context:\n{context}\n\nQuestion: {prompt}"
            
            if system_instruction:
                full_prompt = f"{system_instruction}\n\n{full_prompt}"
            
            # Run the synchronous stream in a thread
            def _generate():
                return self.model.generate_content(full_prompt, stream=True)
            
            response = await asyncio.to_thread(_generate)
            
            for chunk in response:
                if hasattr(chunk, 'text') and chunk.text:
                    yield chunk.text
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")
    
    async def summarize_document(self, content: str, max_length: int = 500) -> str:
        """Summarize a document"""
        prompt = f"""Please provide a comprehensive summary of the following document in approximately {max_length} words. 
        Focus on key points, main arguments, and important findings.

        Document:
        {content}
        """
        
        system_instruction = "You are an expert research assistant specializing in document summarization."
        
        return await self.generate_text(prompt, system_instruction=system_instruction)
    
    async def answer_question(
        self,
        question: str,
        context: Optional[str] = None,
        document_context: Optional[List[str]] = None
    ) -> str:
        """Answer a research question with optional context"""
        if document_context:
            context = "\n\n".join(document_context)
        
        prompt = f"""Based on the provided context, please answer the following research question comprehensively and accurately.
        If the context doesn't contain enough information, state that clearly.

        Question: {question}
        """
        
        system_instruction = """You are an expert research assistant. Provide accurate, well-reasoned answers based on the provided context.
        Cite specific information from the context when possible. If information is not available in the context, clearly state that."""
        
        return await self.generate_text(prompt, context=context, system_instruction=system_instruction)
    
    async def extract_citations(self, content: str) -> List[Dict[str, str]]:
        """Extract citations from document content"""
        prompt = f"""Extract all citations, references, and sources from the following text.
        Return them in a structured format with author names, titles, publication dates, and URLs if available.

        Text:
        {content}
        """
        
        system_instruction = """You are a citation extraction expert. Extract all citations and format them clearly.
        Return citations in a structured format."""
        
        response = await self.generate_text(prompt, system_instruction=system_instruction)
        
        # Parse response into structured citations
        # This is a simplified version - you might want to use JSON mode for better parsing
        citations = []
        lines = response.split('\n')
        current_citation = {}
        
        for line in lines:
            if line.strip():
                if ':' in line:
                    key, value = line.split(':', 1)
                    current_citation[key.strip().lower()] = value.strip()
                else:
                    if current_citation:
                        citations.append(current_citation)
                    current_citation = {'text': line.strip()}
        
        if current_citation:
            citations.append(current_citation)
        
        return citations
    
    async def generate_research_outline(
        self,
        topic: str,
        document_context: Optional[List[str]] = None
    ) -> str:
        """Generate a research paper outline"""
        context = "\n\n".join(document_context) if document_context else None
        
        prompt = f"""Create a comprehensive research paper outline for the following topic.
        Include sections for Introduction, Literature Review, Methodology, Results, Discussion, and Conclusion.
        Provide detailed subsections for each major section.

        Topic: {topic}
        """
        
        system_instruction = """You are an expert academic researcher. Create well-structured research paper outlines following academic standards."""
        
        return await self.generate_text(prompt, context=context, system_instruction=system_instruction)
    
    async def compare_documents(self, documents: List[str]) -> str:
        """Compare multiple documents and identify similarities/differences"""
        combined_context = "\n\n---DOCUMENT SEPARATOR---\n\n".join(
            [f"Document {i+1}:\n{doc}" for i, doc in enumerate(documents)]
        )
        
        prompt = f"""Compare and contrast the following documents. Identify:
        1. Key similarities
        2. Key differences
        3. Complementary information
        4. Conflicting information (if any)
        5. Overall assessment

        Documents:
        {combined_context}
        """
        
        system_instruction = """You are an expert at document analysis and comparison. Provide detailed, structured comparisons."""
        
        return await self.generate_text(prompt, context=combined_context, system_instruction=system_instruction)
    
    async def chat_with_context(
        self,
        messages: List[Dict[str, str]],
        document_context: Optional[str] = None
    ) -> str:
        """Chat with conversation history and document context"""
        # Build conversation history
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
        
        return await self.generate_text(prompt, system_instruction=system_instruction)


# Singleton instance
gemini_service = None


def get_gemini_service() -> GeminiService:
    """Get or create Gemini service instance"""
    global gemini_service
    if gemini_service is None:
        gemini_service = GeminiService()
    return gemini_service


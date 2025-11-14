"""
FastAPI Research Assistant Backend
Main application entry point
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

from app.routes import (
    research, documents, chat, export, academic, search,
    annotations, citations, chat_stream, workspaces, analytics, templates,
    writing, literature, tagging, recommendations, knowledge_graph,
    plagiarism, paper_analysis, research_analysis
)
from app.core.config import settings
from app.core.database import init_db

# Load environment variables
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events"""
    # Startup
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    init_db()
    yield
    # Shutdown
    pass


# Create FastAPI app
app = FastAPI(
    title="Research Assistant API",
    description="AI-powered research assistant using Gemini 2.5 Flash",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(research.router, prefix="/api/research", tags=["Research"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(chat_stream.router, prefix="/api/chat", tags=["Chat"])
app.include_router(export.router, prefix="/api/export", tags=["Export"])
app.include_router(academic.router, prefix="/api/academic", tags=["Academic"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(annotations.router, prefix="/api/annotations", tags=["Annotations"])
app.include_router(citations.router, prefix="/api/citations", tags=["Citations"])
app.include_router(workspaces.router, prefix="/api/workspaces", tags=["Workspaces"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(templates.router, prefix="/api/templates", tags=["Templates"])
app.include_router(writing.router, prefix="/api/writing", tags=["Writing Assistant"])
app.include_router(literature.router, prefix="/api/literature", tags=["Literature Review"])
app.include_router(tagging.router, prefix="/api/tagging", tags=["Smart Tagging"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["Recommendations"])
app.include_router(knowledge_graph.router, prefix="/api/knowledge-graph", tags=["Knowledge Graph"])
app.include_router(plagiarism.router, prefix="/api/plagiarism", tags=["Plagiarism Checker"])
app.include_router(paper_analysis.router, prefix="/api/paper-analysis", tags=["Paper Analysis"])
app.include_router(research_analysis.router, prefix="/api/research-analysis", tags=["Research Analysis"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Research Assistant API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )


"""
Research analysis endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict

from app.services.research_analysis import get_research_analysis_service

router = APIRouter()


class DataExtractionRequest(BaseModel):
    paper_content: str
    data_types: Optional[List[str]] = None


class MethodologyAnalysisRequest(BaseModel):
    paper_content: str


class MethodologySuggestionRequest(BaseModel):
    research_question: str
    research_type: Optional[str] = None


class HypothesisRequest(BaseModel):
    research_topic: str
    context: Optional[str] = None


class ResearchQuestionRequest(BaseModel):
    research_topic: str
    context: Optional[str] = None


class StatisticalAnalysisRequest(BaseModel):
    data_description: str
    analysis_type: Optional[str] = None


@router.post("/extract-data")
async def extract_data(request: DataExtractionRequest):
    """Extract tables, figures, and data from paper"""
    try:
        service = get_research_analysis_service()
        result = await service.extract_data_from_paper(
            paper_content=request.paper_content,
            data_types=request.data_types
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data extraction failed: {str(e)}")


@router.post("/analyze-methodology")
async def analyze_methodology(request: MethodologyAnalysisRequest):
    """Analyze research methodology"""
    try:
        service = get_research_analysis_service()
        result = await service.analyze_methodology(
            paper_content=request.paper_content
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Methodology analysis failed: {str(e)}")


@router.post("/suggest-methodology")
async def suggest_methodology(request: MethodologySuggestionRequest):
    """Suggest appropriate research methodology"""
    try:
        service = get_research_analysis_service()
        result = await service.suggest_methodology(
            research_question=request.research_question,
            research_type=request.research_type
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Methodology suggestion failed: {str(e)}")


@router.post("/generate-hypothesis")
async def generate_hypothesis(request: HypothesisRequest):
    """Generate research hypotheses"""
    try:
        service = get_research_analysis_service()
        result = await service.generate_hypothesis(
            research_topic=request.research_topic,
            context=request.context
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Hypothesis generation failed: {str(e)}")


@router.post("/generate-research-questions")
async def generate_research_questions(request: ResearchQuestionRequest):
    """Generate research questions"""
    try:
        service = get_research_analysis_service()
        questions = await service.generate_research_question(
            research_topic=request.research_topic,
            context=request.context
        )
        return {"questions": questions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Research question generation failed: {str(e)}")


@router.post("/statistical-analysis")
async def suggest_statistical_analysis(request: StatisticalAnalysisRequest):
    """Suggest statistical analysis approaches"""
    try:
        service = get_research_analysis_service()
        result = await service.perform_statistical_analysis(
            data_description=request.data_description,
            analysis_type=request.analysis_type
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Statistical analysis suggestion failed: {str(e)}")


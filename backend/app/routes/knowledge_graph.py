"""
Knowledge Graph endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional

from app.services.knowledge_graph import get_knowledge_graph

router = APIRouter()


@router.post("/build")
async def build_knowledge_graph(document_ids: Optional[str] = None):
    """Build knowledge graph from documents"""
    try:
        graph_service = get_knowledge_graph()
        
        doc_ids = None
        if document_ids:
            doc_ids = [int(id) for id in document_ids.split(",")]
        
        graph = await graph_service.build_graph(doc_ids)
        return graph
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/citation-network")
async def get_citation_network(document_ids: Optional[str] = None):
    """Get citation network"""
    try:
        graph_service = get_knowledge_graph()
        
        doc_ids = None
        if document_ids:
            doc_ids = [int(id) for id in document_ids.split(",")]
        
        network = await graph_service.get_citation_network(doc_ids)
        return network
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/relationships/{document_id}")
async def visualize_relationships(document_id: int, depth: int = 2):
    """Visualize relationships for a document"""
    try:
        graph_service = get_knowledge_graph()
        relationships = await graph_service.visualize_relationships(document_id, depth)
        return relationships
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


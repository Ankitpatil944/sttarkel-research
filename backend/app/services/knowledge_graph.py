"""
Knowledge Graph and Relationship Mapping
Visualizes connections between papers, concepts, and citations
"""
from typing import List, Dict, Optional, Set, Tuple
from app.core.database import get_db
from app.core.gemini_service import get_gemini_service
import json
from collections import defaultdict


class KnowledgeGraph:
    """Service for building and querying knowledge graphs"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
    
    async def build_graph(
        self,
        document_ids: Optional[List[int]] = None
    ) -> Dict:
        """Build knowledge graph from documents"""
        db = get_db()
        cursor = db.cursor()
        
        if document_ids:
            placeholders = ",".join("?" * len(document_ids))
            cursor.execute(f"""
                SELECT id, filename, metadata, content_summary
                FROM documents
                WHERE id IN ({placeholders})
            """, document_ids)
        else:
            cursor.execute("""
                SELECT id, filename, metadata, content_summary
                FROM documents
            """)
        
        rows = cursor.fetchall()
        db.close()
        
        # Build graph structure
        nodes = []
        edges = []
        concepts = defaultdict(list)
        
        for row in rows:
            doc_id, filename, metadata_json, summary = row
            metadata = json.loads(metadata_json) if metadata_json else {}
            
            # Create document node
            node = {
                "id": f"doc_{doc_id}",
                "type": "document",
                "label": filename,
                "data": {
                    "document_id": doc_id,
                    "summary": summary,
                    "tags": metadata.get("tags", []),
                    "category": metadata.get("category")
                }
            }
            nodes.append(node)
            
            # Extract concepts and create concept nodes
            doc_concepts = await self._extract_concepts(summary or "", doc_id)
            for concept in doc_concepts:
                concept_id = f"concept_{concept['name'].lower().replace(' ', '_')}"
                
                # Add concept node if not exists
                if not any(n["id"] == concept_id for n in nodes):
                    nodes.append({
                        "id": concept_id,
                        "type": "concept",
                        "label": concept["name"],
                        "data": {"importance": concept.get("importance", 1)}
                    })
                
                # Create document-concept edge
                edges.append({
                    "source": f"doc_{doc_id}",
                    "target": concept_id,
                    "type": "contains",
                    "weight": concept.get("importance", 1)
                })
                
                concepts[concept["name"]].append(doc_id)
        
        # Create concept-concept edges (co-occurrence)
        concept_edges = self._create_concept_edges(concepts)
        edges.extend(concept_edges)
        
        # Create document-document edges (similarity)
        doc_edges = await self._create_document_edges(rows)
        edges.extend(doc_edges)
        
        return {
            "nodes": nodes,
            "edges": edges,
            "statistics": {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "document_nodes": len([n for n in nodes if n["type"] == "document"]),
                "concept_nodes": len([n for n in nodes if n["type"] == "concept"])
            }
        }
    
    async def _extract_concepts(
        self,
        text: str,
        doc_id: int
    ) -> List[Dict]:
        """Extract key concepts from text"""
        if not text or len(text) < 50:
            return []
        
        prompt = f"""Extract the key concepts, topics, and themes from this research document.
        Focus on:
        1. Main research concepts
        2. Methodologies
        3. Key findings
        4. Important terms
        
        Text: {text[:1000]}
        
        List 5-10 key concepts with their importance (1-5 scale)."""
        
        concepts_text = await self.gemini.generate_text(prompt=prompt)
        
        concepts = []
        for line in concepts_text.split('\n'):
            line = line.strip()
            if not line or len(line) < 3:
                continue
            
            # Extract concept name and importance
            if ':' in line or '-' in line:
                parts = line.replace(':', '-').split('-', 1)
                if len(parts) == 2:
                    name = parts[0].strip().strip('1234567890.*- ').strip()
                    importance_str = parts[1].strip()
                    
                    # Extract importance number
                    importance = 3  # default
                    for char in importance_str:
                        if char.isdigit():
                            importance = int(char)
                            break
                    
                    if name and len(name) > 2:
                        concepts.append({
                            "name": name,
                            "importance": min(5, max(1, importance))
                        })
            else:
                name = line.strip().strip('1234567890.*- ').strip()
                if name and len(name) > 2 and len(name) < 50:
                    concepts.append({
                        "name": name,
                        "importance": 3
                    })
        
        return concepts[:10]
    
    def _create_concept_edges(
        self,
        concepts: Dict[str, List[int]]
    ) -> List[Dict]:
        """Create edges between co-occurring concepts"""
        edges = []
        concept_list = list(concepts.keys())
        
        # Create edges for concepts that appear together
        for i, concept1 in enumerate(concept_list):
            for concept2 in concept_list[i+1:]:
                docs1 = set(concepts[concept1])
                docs2 = set(concepts[concept2])
                
                # If concepts appear in same documents, create edge
                overlap = len(docs1 & docs2)
                if overlap > 0:
                    edges.append({
                        "source": f"concept_{concept1.lower().replace(' ', '_')}",
                        "target": f"concept_{concept2.lower().replace(' ', '_')}",
                        "type": "co_occurs",
                        "weight": overlap
                    })
        
        return edges
    
    async def _create_document_edges(
        self,
        documents: List
    ) -> List[Dict]:
        """Create edges between similar documents"""
        edges = []
        
        for i, doc1 in enumerate(documents):
            doc1_id, doc1_filename, doc1_metadata_json, doc1_summary = doc1
            doc1_metadata = json.loads(doc1_metadata_json) if doc1_metadata_json else {}
            doc1_tags = set(doc1_metadata.get("tags", []))
            doc1_category = doc1_metadata.get("category")
            
            for doc2 in documents[i+1:]:
                doc2_id, doc2_filename, doc2_metadata_json, doc2_summary = doc2
                doc2_metadata = json.loads(doc2_metadata_json) if doc2_metadata_json else {}
                doc2_tags = set(doc2_metadata.get("tags", []))
                doc2_category = doc2_metadata.get("category")
                
                # Calculate similarity
                tag_overlap = len(doc1_tags & doc2_tags)
                category_match = 1 if doc1_category == doc2_category else 0
                
                similarity = tag_overlap + (category_match * 2)
                
                if similarity >= 2:  # Threshold for creating edge
                    edges.append({
                        "source": f"doc_{doc1_id}",
                        "target": f"doc_{doc2_id}",
                        "type": "similar",
                        "weight": similarity
                    })
        
        return edges
    
    async def get_citation_network(
        self,
        document_ids: Optional[List[int]] = None
    ) -> Dict:
        """Build citation network from documents"""
        db = get_db()
        cursor = db.cursor()
        
        if document_ids:
            placeholders = ",".join("?" * len(document_ids))
            cursor.execute(f"""
                SELECT id, filename, metadata
                FROM documents
                WHERE id IN ({placeholders})
            """, document_ids)
        else:
            cursor.execute("SELECT id, filename, metadata FROM documents")
        
        rows = cursor.fetchall()
        db.close()
        
        nodes = []
        edges = []
        
        for row in rows:
            doc_id, filename, metadata_json = row
            metadata = json.loads(metadata_json) if metadata_json else {}
            
            nodes.append({
                "id": f"doc_{doc_id}",
                "label": filename,
                "type": "document",
                "data": {"document_id": doc_id}
            })
            
            # Extract citations from metadata or content
            citations = metadata.get("citations", [])
            for citation in citations:
                cited_title = citation.get("title", "")
                if cited_title:
                    # Check if cited document is in our database
                    cited_doc = self._find_document_by_title(cited_title)
                    if cited_doc:
                        edges.append({
                            "source": f"doc_{doc_id}",
                            "target": f"doc_{cited_doc}",
                            "type": "cites",
                            "weight": 1
                        })
        
        return {
            "nodes": nodes,
            "edges": edges,
            "type": "citation_network"
        }
    
    def _find_document_by_title(self, title: str) -> Optional[int]:
        """Find document ID by title"""
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id FROM documents WHERE filename LIKE ?", (f"%{title[:50]}%",))
        row = cursor.fetchone()
        db.close()
        return row[0] if row else None
    
    async def visualize_relationships(
        self,
        document_id: int,
        depth: int = 2
    ) -> Dict:
        """Visualize relationships for a specific document"""
        db = get_db()
        cursor = db.cursor()
        
        # Get document
        cursor.execute("""
            SELECT id, filename, metadata, content_summary
            FROM documents
            WHERE id = ?
        """, (document_id,))
        row = cursor.fetchone()
        
        if not row:
            db.close()
            raise ValueError("Document not found")
        
        doc_id, filename, metadata_json, summary = row
        metadata = json.loads(metadata_json) if metadata_json else {}
        
        # Build relationship graph
        nodes = [{
            "id": f"doc_{doc_id}",
            "label": filename,
            "type": "document",
            "data": {"document_id": doc_id, "is_central": True}
        }]
        
        edges = []
        
        # Find related documents
        tags = set(metadata.get("tags", []))
        keywords = set(metadata.get("keywords", []))
        category = metadata.get("category")
        
        cursor.execute("""
            SELECT id, filename, metadata
            FROM documents
            WHERE id != ?
        """, (doc_id,))
        
        related_docs = []
        for rel_row in cursor.fetchall():
            rel_id, rel_filename, rel_metadata_json = rel_row
            rel_metadata = json.loads(rel_metadata_json) if rel_metadata_json else {}
            
            rel_tags = set(rel_metadata.get("tags", []))
            rel_keywords = set(rel_metadata.get("keywords", []))
            
            similarity = len(tags & rel_tags) + len(keywords & rel_keywords)
            if rel_metadata.get("category") == category:
                similarity += 2
            
            if similarity > 0:
                related_docs.append({
                    "id": rel_id,
                    "filename": rel_filename,
                    "similarity": similarity
                })
        
        # Add top related documents
        related_docs.sort(key=lambda x: x["similarity"], reverse=True)
        for rel_doc in related_docs[:10]:
            nodes.append({
                "id": f"doc_{rel_doc['id']}",
                "label": rel_doc["filename"],
                "type": "document",
                "data": {"document_id": rel_doc["id"]}
            })
            edges.append({
                "source": f"doc_{doc_id}",
                "target": f"doc_{rel_doc['id']}",
                "type": "related",
                "weight": rel_doc["similarity"]
            })
        
        db.close()
        
        return {
            "central_document": {
                "id": doc_id,
                "filename": filename
            },
            "nodes": nodes,
            "edges": edges,
            "statistics": {
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "related_documents": len(related_docs)
            }
        }


# Singleton instance
knowledge_graph = None


def get_knowledge_graph() -> KnowledgeGraph:
    """Get or create knowledge graph instance"""
    global knowledge_graph
    if knowledge_graph is None:
        knowledge_graph = KnowledgeGraph()
    return knowledge_graph


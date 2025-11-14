"""
Research Paper Recommendation Engine
Provides "Papers like this" suggestions and personalized recommendations
"""
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
from app.core.database import get_db
from app.services.academic_search import get_academic_search_service
import json


class RecommendationEngine:
    """Service for recommending research papers"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
        self.academic_search = get_academic_search_service()
    
    async def find_similar_papers(
        self,
        document_id: int,
        limit: int = 10,
        search_external: bool = True
    ) -> Dict:
        """Find papers similar to a given document"""
        db = get_db()
        cursor = db.cursor()
        
        # Get document details
        cursor.execute("""
            SELECT filename, metadata, content_summary
            FROM documents
            WHERE id = ?
        """, (document_id,))
        row = cursor.fetchone()
        
        if not row:
            db.close()
            raise ValueError("Document not found")
        
        filename, metadata_json, summary = row
        metadata = json.loads(metadata_json) if metadata_json else {}
        
        # Extract key information for similarity search
        tags = metadata.get("tags", [])
        keywords = metadata.get("keywords", [])
        topic = metadata.get("topic") or filename
        
        # Build search query
        search_terms = []
        if topic:
            search_terms.append(topic)
        if keywords:
            search_terms.extend(keywords[:5])
        if tags:
            search_terms.extend(tags[:3])
        
        search_query = " ".join(search_terms[:5])
        
        # Find similar papers in local database
        local_similar = await self._find_local_similar(
            document_id, tags, keywords, topic, limit
        )
        
        # Search external databases if requested
        external_similar = []
        if search_external and search_query:
            try:
                external_results = await self.academic_search.search_all(
                    query=search_query,
                    sources=["semantic_scholar", "arxiv"],
                    limit_per_source=limit // 2
                )
                
                # Combine and format external results
                for source, papers in external_results.items():
                    for paper in papers:
                        external_similar.append({
                            "source": "external",
                            "database": source,
                            "paper": paper,
                            "similarity_reason": f"Similar topic: {topic}"
                        })
            except Exception as e:
                print(f"External search error: {e}")
        
        return {
            "query_document": {
                "id": document_id,
                "filename": filename,
                "topic": topic,
                "tags": tags,
                "keywords": keywords
            },
            "local_similar": local_similar,
            "external_similar": external_similar[:limit],
            "total_recommendations": len(local_similar) + len(external_similar)
        }
    
    async def _find_local_similar(
        self,
        document_id: int,
        tags: List[str],
        keywords: List[str],
        topic: str,
        limit: int
    ) -> List[Dict]:
        """Find similar papers in local database"""
        db = get_db()
        cursor = db.cursor()
        
        # Get all other documents
        cursor.execute("""
            SELECT id, filename, metadata, content_summary
            FROM documents
            WHERE id != ?
        """, (document_id,))
        
        rows = cursor.fetchall()
        db.close()
        
        similarities = []
        tags_set = set(tags)
        keywords_set = set(keywords)
        
        for row in rows:
            doc_id, filename, metadata_json, summary = row
            doc_metadata = json.loads(metadata_json) if metadata_json else {}
            
            doc_tags = set(doc_metadata.get("tags", []))
            doc_keywords = set(doc_metadata.get("keywords", []))
            doc_topic = doc_metadata.get("topic", "")
            
            # Calculate similarity score
            tag_overlap = len(tags_set & doc_tags)
            keyword_overlap = len(keywords_set & doc_keywords)
            topic_similarity = 1 if topic.lower() in doc_topic.lower() or doc_topic.lower() in topic.lower() else 0
            category_match = 1 if doc_metadata.get("category") == doc_metadata.get("category") else 0
            
            similarity_score = (
                tag_overlap * 3 +
                keyword_overlap * 2 +
                topic_similarity * 5 +
                category_match * 2
            )
            
            if similarity_score > 0:
                similarities.append({
                    "id": doc_id,
                    "filename": filename,
                    "summary": summary,
                    "similarity_score": similarity_score,
                    "common_tags": list(tags_set & doc_tags),
                    "common_keywords": list(keywords_set & doc_keywords),
                    "similarity_reason": self._generate_similarity_reason(
                        tag_overlap, keyword_overlap, topic_similarity
                    )
                })
        
        # Sort by similarity and return top results
        similarities.sort(key=lambda x: x["similarity_score"], reverse=True)
        return similarities[:limit]
    
    def _generate_similarity_reason(
        self,
        tag_overlap: int,
        keyword_overlap: int,
        topic_similarity: int
    ) -> str:
        """Generate human-readable similarity reason"""
        reasons = []
        if topic_similarity > 0:
            reasons.append("similar topic")
        if tag_overlap > 0:
            reasons.append(f"{tag_overlap} common tags")
        if keyword_overlap > 0:
            reasons.append(f"{keyword_overlap} common keywords")
        
        return ", ".join(reasons) if reasons else "related content"
    
    async def get_personalized_feed(
        self,
        user_tags: Optional[List[str]] = None,
        user_keywords: Optional[List[str]] = None,
        limit: int = 20
    ) -> List[Dict]:
        """Get personalized paper feed based on user interests"""
        db = get_db()
        cursor = db.cursor()
        
        # Get all documents
        cursor.execute("""
            SELECT id, filename, metadata, content_summary, uploaded_at
            FROM documents
            ORDER BY uploaded_at DESC
        """)
        
        rows = cursor.fetchall()
        db.close()
        
        if not user_tags and not user_keywords:
            # Return recent papers if no preferences
            return [
                {
                    "id": row[0],
                    "filename": row[1],
                    "summary": row[3],
                    "uploaded_at": row[4],
                    "relevance_score": 1.0,
                    "reason": "recent upload"
                }
                for row in rows[:limit]
            ]
        
        # Score documents based on user preferences
        user_tags_set = set(user_tags or [])
        user_keywords_set = set(user_keywords or [])
        
        scored_docs = []
        for row in rows:
            doc_id, filename, metadata_json, summary, uploaded_at = row
            metadata = json.loads(metadata_json) if metadata_json else {}
            
            doc_tags = set(metadata.get("tags", []))
            doc_keywords = set(metadata.get("keywords", []))
            
            tag_match = len(user_tags_set & doc_tags)
            keyword_match = len(user_keywords_set & doc_keywords)
            
            relevance_score = (tag_match * 2) + keyword_match
            
            if relevance_score > 0:
                scored_docs.append({
                    "id": doc_id,
                    "filename": filename,
                    "summary": summary,
                    "uploaded_at": uploaded_at,
                    "relevance_score": relevance_score,
                    "reason": self._generate_relevance_reason(tag_match, keyword_match)
                })
        
        # Sort by relevance
        scored_docs.sort(key=lambda x: x["relevance_score"], reverse=True)
        return scored_docs[:limit]
    
    def _generate_relevance_reason(self, tag_match: int, keyword_match: int) -> str:
        """Generate relevance reason"""
        reasons = []
        if tag_match > 0:
            reasons.append(f"matches {tag_match} of your tags")
        if keyword_match > 0:
            reasons.append(f"matches {keyword_match} of your keywords")
        return ", ".join(reasons) if reasons else "relevant content"
    
    async def get_trending_papers(
        self,
        field: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict]:
        """Get trending papers in a field"""
        # Search external databases for trending papers
        query = field or "machine learning"
        
        try:
            results = await self.academic_search.search_all(
                query=query,
                sources=["semantic_scholar"],
                limit_per_source=limit
            )
            
            trending = []
            for source, papers in results.items():
                for paper in papers:
                    # Sort by citation count if available
                    citation_count = paper.get("citation_count", 0)
                    trending.append({
                        "paper": paper,
                        "trending_score": citation_count,
                        "source": source
                    })
            
            # Sort by trending score
            trending.sort(key=lambda x: x["trending_score"], reverse=True)
            return trending[:limit]
        except Exception as e:
            print(f"Error getting trending papers: {e}")
            return []
    
    async def discover_related_research(
        self,
        document_ids: List[int],
        limit: int = 10
    ) -> List[Dict]:
        """Discover related research based on multiple documents"""
        db = get_db()
        cursor = db.cursor()
        
        # Get all tags and keywords from selected documents
        all_tags = set()
        all_keywords = set()
        topics = []
        
        for doc_id in document_ids:
            cursor.execute("SELECT metadata FROM documents WHERE id = ?", (doc_id,))
            row = cursor.fetchone()
            if row and row[0]:
                metadata = json.loads(row[0])
                all_tags.update(metadata.get("tags", []))
                all_keywords.update(metadata.get("keywords", []))
                if metadata.get("topic"):
                    topics.append(metadata.get("topic"))
        
        db.close()
        
        # Build search query
        search_terms = list(all_tags)[:3] + list(all_keywords)[:3] + topics[:2]
        search_query = " ".join(search_terms[:5])
        
        # Search external databases
        try:
            results = await self.academic_search.search_all(
                query=search_query,
                sources=["semantic_scholar", "arxiv"],
                limit_per_source=limit // 2
            )
            
            related = []
            for source, papers in results.items():
                for paper in papers:
                    related.append({
                        "paper": paper,
                        "source": source,
                        "relevance": "high" if any(term.lower() in paper.get("title", "").lower() for term in search_terms[:3]) else "medium"
                    })
            
            return related[:limit]
        except Exception as e:
            print(f"Error discovering related research: {e}")
            return []


# Singleton instance
recommendation_engine = None


def get_recommendation_engine() -> RecommendationEngine:
    """Get or create recommendation engine instance"""
    global recommendation_engine
    if recommendation_engine is None:
        recommendation_engine = RecommendationEngine()
    return recommendation_engine


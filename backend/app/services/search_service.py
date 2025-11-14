"""
Full-text search service using Whoosh
"""
import os
from whoosh import index
from whoosh.fields import Schema, TEXT, ID, DATETIME
from whoosh.qparser import QueryParser, MultifieldParser
from typing import List, Dict, Optional
from app.core.config import settings
from app.core.database import get_db


class SearchService:
    """Full-text search service using Whoosh"""
    
    INDEX_DIR = "./search_index"
    
    def __init__(self):
        """Initialize search service"""
        os.makedirs(self.INDEX_DIR, exist_ok=True)
        self.schema = Schema(
            id=ID(stored=True, unique=True),
            filename=TEXT(stored=True),
            content=TEXT,
            summary=TEXT,
            file_type=TEXT(stored=True),
            uploaded_at=DATETIME(stored=True)
        )
        self._ensure_index()
    
    def _ensure_index(self):
        """Ensure search index exists"""
        if not index.exists_in(self.INDEX_DIR):
            idx = index.create_in(self.INDEX_DIR, self.schema)
            idx.close()
    
    def get_index(self):
        """Get or create search index"""
        return index.open_dir(self.INDEX_DIR)
    
    async def index_document(
        self,
        doc_id: int,
        filename: str,
        content: str,
        summary: str,
        file_type: str,
        uploaded_at: str
    ):
        """Index a document for search"""
        try:
            idx = self.get_index()
            writer = idx.writer()
            
            writer.update_document(
                id=str(doc_id),
                filename=filename,
                content=content,
                summary=summary,
                file_type=file_type,
                uploaded_at=uploaded_at
            )
            
            writer.commit()
        except Exception as e:
            print(f"Error indexing document {doc_id}: {e}")
    
    async def search(
        self,
        query: str,
        limit: int = 20,
        file_types: Optional[List[str]] = None
    ) -> List[Dict]:
        """Search documents"""
        try:
            idx = self.get_index()
            with idx.searcher() as searcher:
                # Create query parser for multiple fields
                parser = MultifieldParser(
                    ["content", "summary", "filename"],
                    schema=idx.schema
                )
                
                # Parse query
                q = parser.parse(query)
                
                # Apply file type filter if specified
                if file_types:
                    from whoosh.query import And, Term
                    type_query = And([Term("file_type", ft) for ft in file_types])
                    q = And([q, type_query])
                
                # Search
                results = searcher.search(q, limit=limit)
                
                # Format results
                search_results = []
                for result in results:
                    search_results.append({
                        "id": int(result["id"]),
                        "filename": result["filename"],
                        "file_type": result["file_type"],
                        "score": result.score,
                        "highlights": result.highlights("content", top=3)
                    })
                
                return search_results
        except Exception as e:
            raise Exception(f"Search error: {str(e)}")
    
    async def delete_document(self, doc_id: int):
        """Remove document from index"""
        try:
            idx = self.get_index()
            writer = idx.writer()
            writer.delete_by_term("id", str(doc_id))
            writer.commit()
        except Exception as e:
            print(f"Error deleting document {doc_id} from index: {e}")
    
    async def reindex_all(self):
        """Reindex all documents"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("""
                SELECT id, filename, file_type, uploaded_at, content_summary
                FROM documents
            """)
            rows = cursor.fetchall()
            
            idx = self.get_index()
            writer = idx.writer()
            
            for row in rows:
                # Get full content
                from app.services.document_processor import DocumentProcessor
                processor = DocumentProcessor()
                try:
                    content = await processor.extract_text(row[1], row[2])
                except:
                    content = ""
                
                writer.update_document(
                    id=str(row[0]),
                    filename=row[1],
                    content=content,
                    summary=row[4] or "",
                    file_type=row[2],
                    uploaded_at=row[3]
                )
            
            writer.commit()
            db.close()
        except Exception as e:
            raise Exception(f"Reindexing error: {str(e)}")


# Singleton instance
search_service = None


def get_search_service() -> SearchService:
    """Get or create search service instance"""
    global search_service
    if search_service is None:
        search_service = SearchService()
    return search_service


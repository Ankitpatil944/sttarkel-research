"""
Smart Document Tagging and Organization
AI-powered automatic tagging, categorization, and organization
"""
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
from app.core.database import get_db
import json


class SmartTaggingService:
    """Service for intelligent document tagging and organization"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
    
    async def auto_tag_document(
        self,
        document_id: int,
        content: str,
        filename: Optional[str] = None
    ) -> Dict:
        """Automatically tag a document using AI"""
        
        prompt = f"""Analyze this research document and generate relevant tags, categories, and keywords.
        
        Document: {filename or 'Untitled'}
        Content preview: {content[:2000]}
        
        Provide:
        1. Main research topic (1-2 words)
        2. Research area/category
        3. Key topics (5-10 tags)
        4. Keywords (10-15 keywords)
        5. Research methodology (if identifiable)
        6. Suggested folder/category name
        
        Format as structured data."""
        
        system_instruction = """You are an expert at categorizing and tagging research documents.
        Provide accurate, relevant tags that help organize research papers. Use standard academic terminology."""
        
        tags_text = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        # Parse tags from response
        tags_data = self._parse_tags(tags_text)
        
        # Save tags to database
        db = get_db()
        cursor = db.cursor()
        
        # Update document metadata with tags
        cursor.execute("SELECT metadata FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        
        existing_metadata = {}
        if row and row[0]:
            existing_metadata = json.loads(row[0])
        
        existing_metadata.update({
            "tags": tags_data.get("tags", []),
            "keywords": tags_data.get("keywords", []),
            "category": tags_data.get("category"),
            "research_area": tags_data.get("research_area"),
            "topic": tags_data.get("topic"),
            "methodology": tags_data.get("methodology"),
            "auto_tagged": True
        })
        
        cursor.execute(
            "UPDATE documents SET metadata = ? WHERE id = ?",
            (json.dumps(existing_metadata), document_id)
        )
        
        db.commit()
        db.close()
        
        return tags_data
    
    async def extract_keywords(
        self,
        content: str,
        max_keywords: int = 15
    ) -> List[str]:
        """Extract keywords from document content"""
        prompt = f"""Extract the most important keywords from this research document.
        Focus on technical terms, concepts, and research-specific vocabulary.
        
        Content: {content[:3000]}
        
        Extract {max_keywords} keywords. List them one per line."""
        
        keywords_text = await self.gemini.generate_text(prompt=prompt)
        
        keywords = []
        for line in keywords_text.split('\n'):
            keyword = line.strip().strip('-').strip('*').strip()
            if keyword and len(keyword) > 2 and len(keyword) < 50:
                keywords.append(keyword)
        
        return keywords[:max_keywords]
    
    async def categorize_document(
        self,
        content: str,
        filename: Optional[str] = None
    ) -> Dict:
        """Categorize document into research area"""
        prompt = f"""Categorize this research document into a specific research area.
        
        Document: {filename or 'Untitled'}
        Content: {content[:2000]}
        
        Identify:
        1. Primary research field (e.g., Computer Science, Biology, etc.)
        2. Sub-field (e.g., Machine Learning, Genetics, etc.)
        3. Specific research area
        4. Suggested folder/category name"""
        
        category_text = await self.gemini.generate_text(prompt=prompt)
        
        return {
            "category": self._extract_category(category_text),
            "sub_field": self._extract_subfield(category_text),
            "research_area": self._extract_research_area(category_text),
            "folder_name": self._extract_folder_name(category_text)
        }
    
    async def organize_documents(
        self,
        document_ids: Optional[List[int]] = None
    ) -> Dict:
        """Organize documents into smart folders based on topics"""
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
        
        # Group documents by category
        folders = {}
        
        for row in rows:
            doc_id, filename, metadata_json, summary = row
            metadata = json.loads(metadata_json) if metadata_json else {}
            
            category = metadata.get("category", "Uncategorized")
            if category not in folders:
                folders[category] = []
            
            folders[category].append({
                "id": doc_id,
                "filename": filename,
                "summary": summary
            })
        
        return {
            "folders": folders,
            "total_documents": len(rows),
            "folder_count": len(folders)
        }
    
    async def suggest_related_documents(
        self,
        document_id: int,
        limit: int = 5
    ) -> List[Dict]:
        """Suggest related documents based on tags and content"""
        db = get_db()
        cursor = db.cursor()
        
        # Get current document
        cursor.execute("SELECT metadata, content_summary FROM documents WHERE id = ?", (document_id,))
        row = cursor.fetchone()
        
        if not row:
            return []
        
        metadata_json, summary = row
        metadata = json.loads(metadata_json) if metadata_json else {}
        tags = set(metadata.get("tags", []))
        keywords = set(metadata.get("keywords", []))
        
        # Find similar documents
        cursor.execute("SELECT id, filename, metadata, content_summary FROM documents WHERE id != ?", (document_id,))
        all_docs = cursor.fetchall()
        
        similarities = []
        for doc_row in all_docs:
            doc_id, filename, doc_metadata_json, doc_summary = doc_row
            doc_metadata = json.loads(doc_metadata_json) if doc_metadata_json else {}
            doc_tags = set(doc_metadata.get("tags", []))
            doc_keywords = set(doc_metadata.get("keywords", []))
            
            # Calculate similarity
            tag_overlap = len(tags & doc_tags)
            keyword_overlap = len(keywords & doc_keywords)
            category_match = 1 if metadata.get("category") == doc_metadata.get("category") else 0
            
            similarity_score = (tag_overlap * 2) + keyword_overlap + (category_match * 3)
            
            if similarity_score > 0:
                similarities.append({
                    "id": doc_id,
                    "filename": filename,
                    "summary": doc_summary,
                    "similarity_score": similarity_score,
                    "common_tags": list(tags & doc_tags),
                    "common_keywords": list(keywords & doc_keywords)
                })
        
        # Sort by similarity and return top results
        similarities.sort(key=lambda x: x["similarity_score"], reverse=True)
        return similarities[:limit]
    
    def _parse_tags(self, tags_text: str) -> Dict:
        """Parse tags from AI response"""
        tags_data = {
            "tags": [],
            "keywords": [],
            "category": None,
            "research_area": None,
            "topic": None,
            "methodology": None
        }
        
        lines = tags_text.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            line_lower = line.lower()
            
            if 'topic' in line_lower or 'main topic' in line_lower:
                tags_data["topic"] = self._extract_value(line)
            elif 'category' in line_lower or 'research area' in line_lower:
                tags_data["category"] = self._extract_value(line)
                tags_data["research_area"] = self._extract_value(line)
            elif 'methodology' in line_lower or 'method' in line_lower:
                tags_data["methodology"] = self._extract_value(line)
            elif 'keyword' in line_lower or 'key term' in line_lower:
                keywords = self._extract_list(line)
                tags_data["keywords"].extend(keywords)
            elif line.startswith(('-', '*', '1.', '2.', '3.')):
                tag = line.strip('-*1234567890. ').strip()
                if tag and len(tag) > 2:
                    tags_data["tags"].append(tag)
        
        # Clean and deduplicate
        tags_data["tags"] = list(set([t for t in tags_data["tags"] if len(t) < 50]))[:15]
        tags_data["keywords"] = list(set([k for k in tags_data["keywords"] if len(k) < 50]))[:20]
        
        return tags_data
    
    def _extract_value(self, line: str) -> Optional[str]:
        """Extract value after colon or from line"""
        if ':' in line:
            return line.split(':', 1)[1].strip()
        return line.strip('-*1234567890. ').strip()
    
    def _extract_list(self, line: str) -> List[str]:
        """Extract list of items from line"""
        if ':' in line:
            line = line.split(':', 1)[1]
        
        items = []
        for item in line.split(','):
            item = item.strip().strip('-*').strip()
            if item:
                items.append(item)
        
        return items
    
    def _extract_category(self, text: str) -> str:
        """Extract category from text"""
        for line in text.split('\n'):
            if 'field' in line.lower() or 'category' in line.lower():
                return self._extract_value(line)
        return "General"
    
    def _extract_subfield(self, text: str) -> Optional[str]:
        """Extract sub-field from text"""
        for line in text.split('\n'):
            if 'sub' in line.lower() or 'subfield' in line.lower():
                return self._extract_value(line)
        return None
    
    def _extract_research_area(self, text: str) -> Optional[str]:
        """Extract research area from text"""
        for line in text.split('\n'):
            if 'area' in line.lower() or 'domain' in line.lower():
                return self._extract_value(line)
        return None
    
    def _extract_folder_name(self, text: str) -> str:
        """Extract suggested folder name"""
        for line in text.split('\n'):
            if 'folder' in line.lower() or 'category' in line.lower():
                folder = self._extract_value(line)
                if folder:
                    return folder.replace('/', '-').replace('\\', '-')[:50]
        return "Research Papers"


# Singleton instance
smart_tagging_service = None


def get_smart_tagging_service() -> SmartTaggingService:
    """Get or create smart tagging service instance"""
    global smart_tagging_service
    if smart_tagging_service is None:
        smart_tagging_service = SmartTaggingService()
    return smart_tagging_service


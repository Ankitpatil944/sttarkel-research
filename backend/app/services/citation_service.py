"""
Citation management and formatting service
Supports APA, MLA, Chicago, and other formats
"""
import json
import re
from typing import List, Dict, Optional
from datetime import datetime
from app.core.database import get_db
from app.core.gemini_service import get_gemini_service


class CitationService:
    """Service for managing and formatting citations"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
    
    def format_citation(
        self,
        citation_data: Dict,
        format_style: str = "apa"
    ) -> str:
        """Format citation in specified style"""
        if format_style.lower() == "apa":
            return self._format_apa(citation_data)
        elif format_style.lower() == "mla":
            return self._format_mla(citation_data)
        elif format_style.lower() == "chicago":
            return self._format_chicago(citation_data)
        elif format_style.lower() == "ieee":
            return self._format_ieee(citation_data)
        else:
            return self._format_apa(citation_data)  # Default to APA
    
    def _format_apa(self, data: Dict) -> str:
        """Format in APA style"""
        authors = data.get("authors", [])
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.split(",")]
        
        # Format authors
        if len(authors) == 1:
            author_str = authors[0]
        elif len(authors) == 2:
            author_str = f"{authors[0]} & {authors[1]}"
        else:
            author_str = ", ".join(authors[:-1]) + f", & {authors[-1]}"
        
        year = data.get("year", "")
        title = data.get("title", "Untitled")
        journal = data.get("journal", "")
        volume = data.get("volume", "")
        pages = data.get("pages", "")
        doi = data.get("doi", "")
        url = data.get("url", "")
        
        citation = f"{author_str} ({year}). {title}."
        
        if journal:
            citation += f" {journal}"
            if volume:
                citation += f", {volume}"
            if pages:
                citation += f", {pages}"
            citation += "."
        
        if doi:
            citation += f" https://doi.org/{doi}"
        elif url:
            citation += f" {url}"
        
        return citation
    
    def _format_mla(self, data: Dict) -> str:
        """Format in MLA style"""
        authors = data.get("authors", [])
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.split(",")]
        
        if len(authors) == 1:
            author_str = authors[0]
        elif len(authors) == 2:
            author_str = f"{authors[0]} and {authors[1]}"
        else:
            author_str = ", ".join(authors[:-1]) + f", and {authors[-1]}"
        
        title = data.get("title", "Untitled")
        journal = data.get("journal", "")
        year = data.get("year", "")
        pages = data.get("pages", "")
        
        citation = f"{author_str}. \"{title}.\""
        
        if journal:
            citation += f" {journal}"
        if year:
            citation += f" ({year})"
        if pages:
            citation += f": {pages}."
        else:
            citation += "."
        
        return citation
    
    def _format_chicago(self, data: Dict) -> str:
        """Format in Chicago style"""
        authors = data.get("authors", [])
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.split(",")]
        
        if len(authors) == 1:
            author_str = authors[0]
        elif len(authors) == 2:
            author_str = f"{authors[0]} and {authors[1]}"
        else:
            author_str = ", ".join(authors[:-1]) + f", and {authors[-1]}"
        
        title = data.get("title", "Untitled")
        journal = data.get("journal", "")
        year = data.get("year", "")
        volume = data.get("volume", "")
        pages = data.get("pages", "")
        
        citation = f"{author_str}. \"{title}.\" {journal}"
        if volume:
            citation += f" {volume}"
        if year:
            citation += f" ({year})"
        if pages:
            citation += f": {pages}."
        else:
            citation += "."
        
        return citation
    
    def _format_ieee(self, data: Dict) -> str:
        """Format in IEEE style"""
        authors = data.get("authors", [])
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.split(",")]
        
        author_str = ", ".join(authors)
        title = data.get("title", "Untitled")
        journal = data.get("journal", "")
        volume = data.get("volume", "")
        pages = data.get("pages", "")
        year = data.get("year", "")
        
        citation = f"{author_str}, \"{title},\" {journal}"
        if volume:
            citation += f", vol. {volume}"
        if pages:
            citation += f", pp. {pages}"
        if year:
            citation += f", {year}."
        else:
            citation += "."
        
        return citation
    
    async def save_citation(
        self,
        document_id: Optional[int],
        citation_data: Dict,
        format_style: str = "apa"
    ) -> int:
        """Save citation to database"""
        formatted = self.format_citation(citation_data, format_style)
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO citations (
                document_id, citation_text, authors, title, year,
                journal, doi, url, citation_format, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document_id,
            formatted,
            json.dumps(citation_data.get("authors", [])),
            citation_data.get("title"),
            citation_data.get("year"),
            citation_data.get("journal"),
            citation_data.get("doi"),
            citation_data.get("url"),
            format_style,
            json.dumps(citation_data)
        ))
        citation_id = cursor.lastrowid
        db.commit()
        db.close()
        
        return citation_id
    
    async def get_citations(
        self,
        document_id: Optional[int] = None,
        format_style: Optional[str] = None
    ) -> List[Dict]:
        """Get citations from database"""
        db = get_db()
        cursor = db.cursor()
        
        query = "SELECT * FROM citations WHERE 1=1"
        params = []
        
        if document_id:
            query += " AND document_id = ?"
            params.append(document_id)
        
        if format_style:
            query += " AND citation_format = ?"
            params.append(format_style)
        
        query += " ORDER BY created_at DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        db.close()
        
        citations = []
        for row in rows:
            citations.append({
                "id": row[0],
                "document_id": row[1],
                "citation_text": row[2],
                "authors": json.loads(row[3]) if row[3] else [],
                "title": row[4],
                "year": row[5],
                "journal": row[6],
                "doi": row[7],
                "url": row[8],
                "format": row[9],
                "created_at": row[10]
            })
        
        return citations
    
    async def export_bibliography(
        self,
        citation_ids: List[int],
        format_style: str = "apa"
    ) -> str:
        """Export bibliography in specified format"""
        db = get_db()
        cursor = db.cursor()
        
        placeholders = ",".join("?" * len(citation_ids))
        cursor.execute(f"""
            SELECT metadata FROM citations
            WHERE id IN ({placeholders})
        """, citation_ids)
        
        rows = cursor.fetchall()
        db.close()
        
        citations = []
        for row in rows:
            data = json.loads(row[0])
            citations.append(self.format_citation(data, format_style))
        
        return "\n".join(citations)
    
    async def extract_citations_from_text(self, text: str) -> List[Dict]:
        """Extract citation information from text using AI"""
        prompt = f"""Extract all citations and references from the following academic text.
        For each citation, identify:
        1. Author names
        2. Publication year
        3. Title
        4. Journal/Conference name (if applicable)
        5. DOI or URL (if mentioned)
        6. Page numbers (if mentioned)
        
        Text:
        {text}
        
        Format your response as a JSON array of citation objects with the above fields."""
        
        system_instruction = """You are an expert at extracting citation information from academic texts.
        Return only valid JSON array of citation objects."""
        
        try:
            response = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            # Try to parse JSON from response
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                citations = json.loads(json_match.group())
                return citations
            else:
                # Fallback: parse manually
                return self._parse_citations_manual(response)
        except Exception as e:
            return []
    
    def _parse_citations_manual(self, text: str) -> List[Dict]:
        """Manually parse citations from text"""
        citations = []
        lines = text.split('\n')
        current_citation = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_citation:
                    citations.append(current_citation)
                    current_citation = {}
                continue
            
            # Try to extract citation fields
            if 'author' in line.lower() or 'authors' in line.lower():
                authors_match = re.search(r':\s*(.+)', line)
                if authors_match:
                    current_citation['authors'] = [a.strip() for a in authors_match.group(1).split(',')]
            
            if 'year' in line.lower():
                year_match = re.search(r'\b(19|20)\d{2}\b', line)
                if year_match:
                    current_citation['year'] = year_match.group()
            
            if 'title' in line.lower():
                title_match = re.search(r':\s*(.+)', line)
                if title_match:
                    current_citation['title'] = title_match.group(1)
            
            if 'journal' in line.lower() or 'conference' in line.lower():
                journal_match = re.search(r':\s*(.+)', line)
                if journal_match:
                    current_citation['journal'] = journal_match.group(1)
            
            if 'doi' in line.lower():
                doi_match = re.search(r'(10\.\d+/[^\s]+)', line)
                if doi_match:
                    current_citation['doi'] = doi_match.group(1)
        
        if current_citation:
            citations.append(current_citation)
        
        return citations
    
    async def validate_citation(self, citation_data: Dict) -> Dict:
        """Validate citation data and check if it's complete"""
        issues = []
        warnings = []
        
        # Check required fields
        if not citation_data.get("authors") and not citation_data.get("author"):
            issues.append("Missing author information")
        
        if not citation_data.get("title"):
            issues.append("Missing title")
        
        if not citation_data.get("year"):
            warnings.append("Missing publication year")
        
        # Validate year format
        if citation_data.get("year"):
            year = str(citation_data["year"])
            if not re.match(r'^(19|20)\d{2}$', year):
                issues.append(f"Invalid year format: {year}")
        
        # Validate DOI format
        if citation_data.get("doi"):
            doi = citation_data["doi"]
            if not re.match(r'^10\.\d+/', doi):
                issues.append(f"Invalid DOI format: {doi}")
        
        # Check completeness
        completeness_score = 100
        required_fields = ["authors", "title", "year"]
        optional_fields = ["journal", "doi", "pages", "volume"]
        
        for field in required_fields:
            if not citation_data.get(field):
                completeness_score -= 30
        
        for field in optional_fields:
            if not citation_data.get(field):
                completeness_score -= 5
        
        completeness_score = max(0, completeness_score)
        
        return {
            "valid": len(issues) == 0,
            "completeness_score": completeness_score,
            "issues": issues,
            "warnings": warnings
        }
    
    async def build_citation_network(self, citation_ids: List[int]) -> Dict:
        """Build a citation network visualization"""
        db = get_db()
        cursor = db.cursor()
        
        placeholders = ",".join("?" * len(citation_ids))
        cursor.execute(f"""
            SELECT id, authors, title, year, journal, metadata
            FROM citations
            WHERE id IN ({placeholders})
        """, citation_ids)
        
        citations = cursor.fetchall()
        db.close()
        
        nodes = []
        edges = []
        
        for cit_id, authors, title, year, journal, metadata in citations:
            nodes.append({
                "id": cit_id,
                "label": title or "Untitled",
                "authors": json.loads(authors) if authors else [],
                "year": year,
                "journal": journal
            })
            
            # Try to find connections based on authors or journals
            if metadata:
                try:
                    meta = json.loads(metadata)
                    if meta.get("related_citations"):
                        for related_id in meta["related_citations"]:
                            if related_id in citation_ids:
                                edges.append({
                                    "source": cit_id,
                                    "target": related_id,
                                    "type": "related"
                                })
                except:
                    pass
        
        return {
            "nodes": nodes,
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges)
        }
    
    async def auto_generate_bibliography(
        self,
        document_ids: Optional[List[int]] = None,
        format_style: str = "apa"
    ) -> str:
        """Auto-generate bibliography from documents"""
        db = get_db()
        cursor = db.cursor()
        
        if document_ids:
            placeholders = ",".join("?" * len(document_ids))
            cursor.execute(f"""
                SELECT metadata FROM citations
                WHERE document_id IN ({placeholders})
            """, document_ids)
        else:
            cursor.execute("SELECT metadata FROM citations ORDER BY created_at DESC")
        
        rows = cursor.fetchall()
        db.close()
        
        citations = []
        for row in rows:
            if row[0]:
                try:
                    data = json.loads(row[0])
                    citations.append(self.format_citation(data, format_style))
                except:
                    continue
        
        return "\n".join(citations)


# Singleton instance
citation_service = None


def get_citation_service() -> CitationService:
    """Get or create citation service instance"""
    global citation_service
    if citation_service is None:
        citation_service = CitationService()
    return citation_service


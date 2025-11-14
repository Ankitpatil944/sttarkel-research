"""
Automated Literature Review Generator
Analyzes multiple papers and generates comprehensive literature reviews
"""
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
from app.services.document_processor import DocumentProcessor


class LiteratureReviewGenerator:
    """Service for generating automated literature reviews"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
        self.processor = DocumentProcessor()
    
    async def generate_literature_review(
        self,
        document_ids: List[int],
        topic: str,
        focus_areas: Optional[List[str]] = None,
        structure: str = "standard"
    ) -> Dict:
        """Generate a comprehensive literature review"""
        
        # Get document contents
        from app.core.database import get_db
        db = get_db()
        cursor = db.cursor()
        
        papers = []
        for doc_id in document_ids:
            cursor.execute("SELECT filepath, file_type, filename FROM documents WHERE id = ?", (doc_id,))
            row = cursor.fetchone()
            if row:
                filepath, file_type, filename = row
                content = await self.processor.extract_text(filepath, file_type)
                papers.append({
                    "id": doc_id,
                    "filename": filename,
                    "content": content[:5000]  # Limit content for processing
                })
        
        db.close()
        
        if not papers:
            raise ValueError("No documents found")
        
        # Generate literature review
        papers_text = "\n\n---PAPER SEPARATOR---\n\n".join(
            [f"Paper: {p['filename']}\n{p['content']}" for p in papers]
        )
        
        focus_text = ""
        if focus_areas:
            focus_text = f"\nFocus areas: {', '.join(focus_areas)}"
        
        prompt = f"""Generate a comprehensive literature review on the topic: {topic}
        
        Based on the following research papers:
        {papers_text}
        
        {focus_text}
        
        Create a structured literature review that includes:
        1. Introduction and overview
        2. Key themes and findings from the papers
        3. Synthesis of research findings
        4. Identification of research gaps
        5. Conclusions and future directions
        
        Structure: {structure}
        """
        
        system_instruction = """You are an expert at synthesizing research literature. Create comprehensive,
        well-structured literature reviews that synthesize findings from multiple papers, identify patterns,
        and highlight research gaps. Use academic writing style."""
        
        review_content = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        # Identify research gaps
        gaps = await self._identify_research_gaps(papers, topic)
        
        # Synthesize findings
        synthesis = await self._synthesize_findings(papers, topic)
        
        return {
            "topic": topic,
            "literature_review": review_content,
            "research_gaps": gaps,
            "synthesis": synthesis,
            "papers_analyzed": len(papers),
            "structure": structure,
            "word_count": len(review_content.split())
        }
    
    async def _identify_research_gaps(
        self,
        papers: List[Dict],
        topic: str
    ) -> List[Dict]:
        """Identify research gaps in the literature"""
        papers_summary = "\n".join([f"- {p['filename']}" for p in papers])
        
        prompt = f"""Based on the following papers on {topic}, identify research gaps and areas for future research.
        
        Papers analyzed:
        {papers_summary}
        
        Identify:
        1. Underexplored areas
        2. Contradictory findings that need resolution
        3. Methodological gaps
        4. Theoretical gaps
        5. Practical application gaps
        
        Provide specific, actionable research gaps."""
        
        gaps_text = await self.gemini.generate_text(prompt=prompt)
        
        gaps = []
        for line in gaps_text.split('\n'):
            line = line.strip()
            if line and (line.startswith(('1.', '2.', '3.', '-', '*')) or len(line) > 30):
                gaps.append({
                    "description": line,
                    "category": self._categorize_gap(line)
                })
        
        return gaps[:10]  # Top 10 gaps
    
    async def _synthesize_findings(
        self,
        papers: List[Dict],
        topic: str
    ) -> Dict:
        """Synthesize findings from multiple papers"""
        papers_content = "\n\n---\n\n".join([p['content'][:2000] for p in papers])
        
        prompt = f"""Synthesize the key findings from these papers on {topic}:
        
        {papers_content}
        
        Provide:
        1. Common themes across papers
        2. Key findings consensus
        3. Contradictory findings
        4. Emerging patterns
        5. Overall conclusions"""
        
        synthesis_text = await self.gemini.generate_text(prompt=prompt)
        
        return {
            "summary": synthesis_text,
            "themes": await self._extract_themes(synthesis_text),
            "consensus": await self._identify_consensus(papers, topic),
            "contradictions": await self._identify_contradictions(papers, topic)
        }
    
    def _categorize_gap(self, gap_text: str) -> str:
        """Categorize research gap"""
        gap_lower = gap_text.lower()
        if any(word in gap_lower for word in ['method', 'methodology', 'approach']):
            return "methodological"
        elif any(word in gap_lower for word in ['theory', 'theoretical', 'framework']):
            return "theoretical"
        elif any(word in gap_lower for word in ['application', 'practice', 'implementation']):
            return "practical"
        else:
            return "general"
    
    async def _extract_themes(self, synthesis: str) -> List[str]:
        """Extract main themes from synthesis"""
        prompt = f"""Extract the main research themes from this synthesis:
        
        {synthesis}
        
        List the key themes (one per line)."""
        
        themes_text = await self.gemini.generate_text(prompt=prompt)
        return [t.strip() for t in themes_text.split('\n') if t.strip() and len(t.strip()) > 5][:10]
    
    async def _identify_consensus(
        self,
        papers: List[Dict],
        topic: str
    ) -> List[str]:
        """Identify areas of consensus"""
        prompt = f"""Based on these papers on {topic}, identify areas where researchers agree:
        
        Papers: {len(papers)} papers analyzed
        
        List key areas of consensus."""
        
        consensus_text = await self.gemini.generate_text(prompt=prompt)
        return [c.strip() for c in consensus_text.split('\n') if c.strip() and len(c.strip()) > 10][:5]
    
    async def _identify_contradictions(
        self,
        papers: List[Dict],
        topic: str
    ) -> List[Dict]:
        """Identify contradictory findings"""
        prompt = f"""Based on these papers on {topic}, identify contradictory or conflicting findings:
        
        Papers: {len(papers)} papers analyzed
        
        List contradictions with brief explanations."""
        
        contradictions_text = await self.gemini.generate_text(prompt=prompt)
        
        contradictions = []
        for line in contradictions_text.split('\n'):
            line = line.strip()
            if line and len(line) > 20:
                contradictions.append({"description": line})
        
        return contradictions[:5]


# Singleton instance
literature_review_generator = None


def get_literature_review_generator() -> LiteratureReviewGenerator:
    """Get or create literature review generator instance"""
    global literature_review_generator
    if literature_review_generator is None:
        literature_review_generator = LiteratureReviewGenerator()
    return literature_review_generator


"""
Paper analysis service
Analyzes research papers for gaps, keywords, abstract generation, and related papers
"""
import re
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
from app.services.academic_search import get_academic_search_service


class PaperAnalysisService:
    """Service for analyzing research papers"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
        self.academic_search = get_academic_search_service()
    
    async def identify_research_gaps(
        self,
        paper_content: str,
        related_papers: Optional[List[str]] = None
    ) -> Dict:
        """Identify research gaps in a paper"""
        prompt = f"""Analyze the following research paper and identify research gaps.
        
        Paper content:
        {paper_content[:3000]}
        
        Identify:
        1. Areas where research is incomplete
        2. Questions that remain unanswered
        3. Limitations mentioned in the paper
        4. Future research directions suggested
        5. Potential gaps in methodology or analysis
        
        Format your response as structured analysis with specific gap descriptions."""
        
        system_instruction = """You are an expert research analyst. Identify research gaps and limitations
        in academic papers. Be specific and actionable in your analysis."""
        
        try:
            analysis = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            gaps = self._extract_gaps(analysis)
            
            return {
                "analysis": analysis,
                "gaps": gaps,
                "gap_count": len(gaps),
                "recommendations": self._extract_recommendations(analysis)
            }
        except Exception as e:
            return {
                "error": f"Could not analyze research gaps: {str(e)}",
                "gaps": [],
                "gap_count": 0
            }
    
    def _extract_gaps(self, analysis: str) -> List[Dict]:
        """Extract structured gaps from analysis"""
        gaps = []
        lines = analysis.split('\n')
        current_gap = None
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_gap:
                    gaps.append(current_gap)
                    current_gap = None
                continue
            
            # Check if line indicates a new gap
            if any(marker in line for marker in ['1.', '2.', '3.', '4.', '5.', '-', '*', 'Gap', 'gap']):
                if current_gap:
                    gaps.append(current_gap)
                
                current_gap = {
                    "description": line,
                    "category": self._categorize_gap(line),
                    "priority": "medium"
                }
            elif current_gap and len(line) > 10:
                current_gap["description"] += " " + line
        
        if current_gap:
            gaps.append(current_gap)
        
        return gaps[:10]  # Limit to top 10
    
    def _categorize_gap(self, text: str) -> str:
        """Categorize gap type"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['method', 'methodology', 'approach']):
            return "methodology"
        elif any(word in text_lower for word in ['data', 'dataset', 'sample']):
            return "data"
        elif any(word in text_lower for word in ['theory', 'theoretical', 'conceptual']):
            return "theoretical"
        elif any(word in text_lower for word in ['analysis', 'evaluation', 'assessment']):
            return "analysis"
        else:
            return "general"
    
    def _extract_recommendations(self, analysis: str) -> List[str]:
        """Extract recommendations from analysis"""
        recommendations = []
        lines = analysis.split('\n')
        
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['recommend', 'suggest', 'should', 'consider', 'future']):
                if len(line) > 20:
                    recommendations.append(line)
        
        return recommendations[:5]
    
    async def extract_keywords(
        self,
        paper_content: str,
        max_keywords: int = 10
    ) -> List[Dict]:
        """Extract keywords from paper content"""
        prompt = f"""Extract the most important keywords and key phrases from the following research paper.
        Focus on:
        1. Main research topics
        2. Methodologies used
        3. Key concepts
        4. Important technical terms
        
        Paper content:
        {paper_content[:2000]}
        
        Provide {max_keywords} keywords, ranked by importance."""
        
        system_instruction = """Extract relevant keywords from academic papers. Return keywords
        as a comma-separated list, ranked by importance."""
        
        try:
            response = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            # Extract keywords from response
            keywords = self._parse_keywords(response, max_keywords)
            
            return keywords
        except Exception as e:
            # Fallback: extract using simple frequency analysis
            return self._extract_keywords_frequency(paper_content, max_keywords)
    
    def _parse_keywords(self, text: str, max_keywords: int) -> List[Dict]:
        """Parse keywords from AI response"""
        keywords = []
        
        # Try to find comma-separated list
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if ',' in line or ';' in line:
                # Split by comma or semicolon
                items = re.split(r'[,;]', line)
                for item in items:
                    item = item.strip()
                    if item and len(item) > 2:
                        keywords.append({
                            "keyword": item,
                            "relevance": 1.0 - (len(keywords) * 0.1)  # Decreasing relevance
                        })
                        if len(keywords) >= max_keywords:
                            break
                break
        
        # If no keywords found, try numbered list
        if not keywords:
            for line in lines:
                line = line.strip()
                if re.match(r'^\d+[\.\)]\s+', line):
                    keyword = re.sub(r'^\d+[\.\)]\s+', '', line)
                    if keyword and len(keyword) > 2:
                        keywords.append({
                            "keyword": keyword,
                            "relevance": 1.0 - (len(keywords) * 0.1)
                        })
                        if len(keywords) >= max_keywords:
                            break
        
        return keywords[:max_keywords]
    
    def _extract_keywords_frequency(self, text: str, max_keywords: int) -> List[Dict]:
        """Fallback: extract keywords using frequency analysis"""
        # Simple frequency-based extraction
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        
        # Filter common stop words
        stop_words = {'this', 'that', 'with', 'from', 'have', 'been', 'were', 'their', 'there', 'these', 'those',
                     'which', 'would', 'could', 'should', 'about', 'after', 'before', 'during', 'while', 'where',
                     'research', 'study', 'paper', 'article', 'analysis', 'method', 'result', 'conclusion'}
        
        word_freq = {}
        for word in words:
            if word not in stop_words and len(word) > 3:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        
        keywords = []
        for word, freq in sorted_words[:max_keywords]:
            keywords.append({
                "keyword": word.title(),
                "relevance": min(1.0, freq / 10.0)  # Normalize relevance
            })
        
        return keywords
    
    async def generate_abstract(
        self,
        paper_content: str,
        max_length: int = 250
    ) -> Dict:
        """Generate an abstract from paper content"""
        prompt = f"""Generate a concise abstract for the following research paper.
        The abstract should be approximately {max_length} words and include:
        1. Background/Context (1-2 sentences)
        2. Methods (1-2 sentences)
        3. Key Results (2-3 sentences)
        4. Conclusions (1-2 sentences)
        
        Paper content:
        {paper_content[:4000]}
        
        Generate a well-structured abstract."""
        
        system_instruction = """You are an expert at writing academic abstracts. Generate concise,
        informative abstracts that accurately summarize research papers."""
        
        try:
            abstract = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            # Trim to max length if needed
            words = abstract.split()
            if len(words) > max_length:
                abstract = ' '.join(words[:max_length]) + "..."
            
            return {
                "abstract": abstract,
                "word_count": len(abstract.split()),
                "max_length": max_length
            }
        except Exception as e:
            return {
                "error": f"Could not generate abstract: {str(e)}",
                "abstract": None
            }
    
    async def find_related_papers(
        self,
        paper_content: str,
        max_results: int = 10
    ) -> List[Dict]:
        """Find related papers using academic search"""
        # Extract key terms for search
        keywords = await self.extract_keywords(paper_content, max_keywords=5)
        search_query = " ".join([kw["keyword"] for kw in keywords[:3]])
        
        if not search_query:
            # Fallback: use first sentence or title
            sentences = paper_content.split('.')
            search_query = sentences[0][:100] if sentences else paper_content[:100]
        
        try:
            # Search academic databases
            results = await self.academic_search.search_all(
                query=search_query,
                sources=["semantic_scholar", "arxiv"],
                limit_per_source=max_results // 2
            )
            
            # Combine results
            all_papers = []
            for source, papers in results.items():
                for paper in papers:
                    paper["source"] = source
                    all_papers.append(paper)
            
            # Remove duplicates based on title
            seen_titles = set()
            unique_papers = []
            for paper in all_papers:
                title = paper.get("title", "").lower()
                if title and title not in seen_titles:
                    seen_titles.add(title)
                    unique_papers.append(paper)
            
            return unique_papers[:max_results]
        except Exception as e:
            return []


# Singleton instance
paper_analysis_service = None


def get_paper_analysis_service() -> PaperAnalysisService:
    """Get or create paper analysis service instance"""
    global paper_analysis_service
    if paper_analysis_service is None:
        paper_analysis_service = PaperAnalysisService()
    return paper_analysis_service


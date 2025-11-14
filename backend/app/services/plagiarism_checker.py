"""
Plagiarism checker service
Detects similarity between text and uploaded documents or external sources
"""
import difflib
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
from app.core.database import get_db
import re


class PlagiarismChecker:
    """Service for checking plagiarism and similarity"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
    
    async def check_similarity(
        self,
        text: str,
        document_ids: Optional[List[int]] = None,
        threshold: float = 0.7
    ) -> Dict:
        """Check similarity against uploaded documents"""
        matches = []
        
        # Get documents from database
        db = get_db()
        cursor = db.cursor()
        
        if document_ids:
            placeholders = ",".join("?" * len(document_ids))
            query = f"""
                SELECT id, filename, content, file_type
                FROM documents
                WHERE id IN ({placeholders})
            """
            cursor.execute(query, document_ids)
        else:
            cursor.execute("""
                SELECT id, filename, content, file_type
                FROM documents
                ORDER BY uploaded_at DESC
                LIMIT 50
            """)
        
        documents = cursor.fetchall()
        db.close()
        
        # Check similarity with each document
        for doc_id, filename, content, file_type in documents:
            if not content:
                continue
            
            similarity = self._calculate_similarity(text, content)
            
            if similarity >= threshold:
                # Find matching passages
                matching_passages = self._find_matching_passages(text, content)
                
                matches.append({
                    "document_id": doc_id,
                    "filename": filename,
                    "file_type": file_type,
                    "similarity_score": round(similarity, 3),
                    "matching_passages": matching_passages[:5]  # Limit to top 5
                })
        
        # Sort by similarity score
        matches.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        # Calculate overall similarity percentage
        max_similarity = matches[0]["similarity_score"] if matches else 0.0
        
        return {
            "overall_similarity": round(max_similarity * 100, 2),
            "matches": matches,
            "match_count": len(matches),
            "threshold": threshold
        }
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts using sequence matching"""
        # Normalize texts
        text1_normalized = self._normalize_text(text1)
        text2_normalized = self._normalize_text(text2)
        
        # Use SequenceMatcher for similarity
        similarity = difflib.SequenceMatcher(None, text1_normalized, text2_normalized).ratio()
        
        return similarity
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison"""
        # Convert to lowercase
        text = text.lower()
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove punctuation for better matching
        text = re.sub(r'[^\w\s]', '', text)
        return text.strip()
    
    def _find_matching_passages(self, text1: str, text2: str, min_length: int = 20) -> List[Dict]:
        """Find matching passages between two texts"""
        passages = []
        
        # Split into sentences
        sentences1 = re.split(r'[.!?]+', text1)
        sentences2 = re.split(r'[.!?]+', text2)
        
        sentences1 = [s.strip() for s in sentences1 if len(s.strip()) >= min_length]
        sentences2 = [s.strip() for s in sentences2 if len(s.strip()) >= min_length]
        
        # Check each sentence pair
        for i, sent1 in enumerate(sentences1):
            for j, sent2 in enumerate(sentences2):
                similarity = difflib.SequenceMatcher(
                    None,
                    self._normalize_text(sent1),
                    self._normalize_text(sent2)
                ).ratio()
                
                if similarity >= 0.6:  # Lower threshold for passage matching
                    passages.append({
                        "text": sent1,
                        "similarity": round(similarity, 3),
                        "position_in_text": i,
                        "matched_sentence": sent2[:100] + "..." if len(sent2) > 100 else sent2
                    })
        
        # Sort by similarity
        passages.sort(key=lambda x: x["similarity"], reverse=True)
        
        return passages[:10]  # Return top 10 matches
    
    async def check_against_external_sources(
        self,
        text: str,
        sources: Optional[List[str]] = None
    ) -> Dict:
        """Check similarity against external sources using AI"""
        prompt = f"""Analyze the following text and check if it might be similar to well-known published works
        or common academic content. Identify any potential plagiarism concerns.
        
        Text:
        {text[:2000]}
        
        Provide:
        1. Overall originality assessment
        2. Potential sources of similarity
        3. Specific passages that might need citation
        4. Recommendations for improvement
        
        Format as structured analysis."""
        
        system_instruction = """You are an expert academic integrity checker. Analyze texts for potential
        plagiarism and provide constructive feedback on originality and proper citation needs."""
        
        try:
            analysis = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            return {
                "analysis": analysis,
                "recommendations": self._extract_recommendations(analysis),
                "risk_level": self._assess_risk_level(analysis)
            }
        except Exception as e:
            return {
                "error": f"Could not analyze against external sources: {str(e)}",
                "analysis": None
            }
    
    def _extract_recommendations(self, analysis: str) -> List[str]:
        """Extract recommendations from analysis"""
        recommendations = []
        lines = analysis.split('\n')
        
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['recommend', 'suggest', 'consider', 'should', 'need']):
                if len(line) > 15:
                    recommendations.append(line)
        
        return recommendations[:5]
    
    def _assess_risk_level(self, analysis: str) -> str:
        """Assess plagiarism risk level"""
        analysis_lower = analysis.lower()
        
        if any(word in analysis_lower for word in ['high risk', 'significant similarity', 'plagiarism']):
            return "high"
        elif any(word in analysis_lower for word in ['moderate', 'some similarity', 'citation needed']):
            return "moderate"
        else:
            return "low"


# Singleton instance
plagiarism_checker = None


def get_plagiarism_checker() -> PlagiarismChecker:
    """Get or create plagiarism checker instance"""
    global plagiarism_checker
    if plagiarism_checker is None:
        plagiarism_checker = PlagiarismChecker()
    return plagiarism_checker


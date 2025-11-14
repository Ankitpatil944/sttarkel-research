"""
AI-Powered Research Paper Writing Assistant
Generates paper sections, provides grammar checking, and writing suggestions
"""
import re
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
try:
    import textstat
    TEXTSTAT_AVAILABLE = True
except ImportError:
    TEXTSTAT_AVAILABLE = False


class WritingAssistant:
    """Service for AI-powered research paper writing assistance"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
    
    async def generate_section(
        self,
        section_type: str,
        topic: str,
        context: Optional[str] = None,
        previous_sections: Optional[List[str]] = None,
        requirements: Optional[Dict] = None
    ) -> Dict:
        """Generate a research paper section"""
        
        section_prompts = {
            "introduction": """Write a comprehensive Introduction section for a research paper.
            Include:
            1. Background and context
            2. Problem statement
            3. Research objectives
            4. Significance of the research
            5. Paper structure overview
            
            Topic: {topic}""",
            
            "methods": """Write a detailed Methodology section for a research paper.
            Include:
            1. Research design
            2. Data collection methods
            3. Analysis procedures
            4. Ethical considerations (if applicable)
            5. Limitations
            
            Topic: {topic}""",
            
            "results": """Write a Results section for a research paper.
            Include:
            1. Key findings
            2. Statistical analysis results
            3. Tables and figures descriptions
            4. Patterns and trends observed
            5. Objective presentation of data
            
            Topic: {topic}""",
            
            "discussion": """Write a Discussion section for a research paper.
            Include:
            1. Interpretation of results
            2. Comparison with previous research
            3. Implications of findings
            4. Limitations
            5. Future research directions
            
            Topic: {topic}""",
            
            "abstract": """Write an Abstract for a research paper.
            Include:
            1. Background (1-2 sentences)
            2. Methods (1-2 sentences)
            3. Key results (2-3 sentences)
            4. Conclusions (1-2 sentences)
            
            Keep it concise (150-250 words).
            Topic: {topic}""",
            
            "conclusion": """Write a Conclusion section for a research paper.
            Include:
            1. Summary of main findings
            2. Contributions to the field
            3. Practical implications
            4. Future research directions
            
            Topic: {topic}"""
        }
        
        prompt_template = section_prompts.get(section_type.lower(), section_prompts["introduction"])
        prompt = prompt_template.format(topic=topic)
        
        if context:
            prompt += f"\n\nContext from your research:\n{context}"
        
        if previous_sections:
            prompt += "\n\nPrevious sections:\n"
            for i, section in enumerate(previous_sections, 1):
                prompt += f"\nSection {i}:\n{section}\n"
        
        if requirements:
            req_text = "\n".join([f"- {k}: {v}" for k, v in requirements.items()])
            prompt += f"\n\nAdditional requirements:\n{req_text}"
        
        system_instruction = """You are an expert academic writer. Write high-quality, well-structured research paper sections.
        Use formal academic language, proper citations, and ensure logical flow. Follow academic writing standards."""
        
        content = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        return {
            "section_type": section_type,
            "content": content,
            "word_count": len(content.split()),
            "suggestions": await self._generate_suggestions(content, section_type)
        }
    
    async def check_grammar_and_style(
        self,
        text: str,
        style: str = "academic"
    ) -> Dict:
        """Check grammar and style of text"""
        prompt = f"""Review the following text for grammar, style, and academic writing quality.
        Provide specific suggestions for improvement.
        
        Text:
        {text}
        
        Check for:
        1. Grammar errors
        2. Style issues
        3. Academic writing conventions
        4. Clarity and conciseness
        5. Proper terminology usage
        """
        
        system_instruction = """You are an expert academic writing editor. Provide constructive, specific feedback
        on grammar, style, and academic writing quality. Format your response as a structured list of issues and suggestions."""
        
        feedback = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        # Extract issues and suggestions
        issues = self._parse_feedback(feedback)
        
        return {
            "feedback": feedback,
            "issues": issues,
            "score": self._calculate_quality_score(issues),
            "suggestions": self._extract_suggestions(feedback)
        }
    
    async def provide_writing_suggestions(
        self,
        text: str,
        context: Optional[str] = None
    ) -> List[Dict]:
        """Provide real-time writing suggestions"""
        prompt = f"""Analyze the following text and provide specific, actionable writing suggestions.
        Focus on:
        1. Clarity improvements
        2. Sentence structure
        3. Word choice
        4. Flow and coherence
        5. Academic tone
        
        Text:
        {text}
        """
        
        if context:
            prompt += f"\n\nContext: {context}"
        
        system_instruction = """Provide specific, actionable writing suggestions. For each suggestion,
        indicate the location (sentence/paragraph) and provide an improved version."""
        
        suggestions_text = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        return self._parse_suggestions(suggestions_text)
    
    async def improve_text(
        self,
        text: str,
        focus: Optional[str] = None
    ) -> Dict:
        """Improve text based on suggestions"""
        focus_options = {
            "clarity": "Improve clarity and readability",
            "conciseness": "Make the text more concise",
            "academic_tone": "Enhance academic writing tone",
            "flow": "Improve logical flow and coherence",
            "grammar": "Fix grammar and syntax issues"
        }
        
        focus_text = focus_options.get(focus, "general improvement")
        
        prompt = f"""Improve the following text with focus on {focus_text}.
        Maintain the original meaning and academic style.
        
        Original text:
        {text}
        
        Provide the improved version."""
        
        system_instruction = """You are an expert academic writing editor. Improve the text while maintaining
        its original meaning, academic style, and technical accuracy."""
        
        improved = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        return {
            "original": text,
            "improved": improved,
            "changes": await self._identify_changes(text, improved)
        }
    
    def _parse_feedback(self, feedback: str) -> List[Dict]:
        """Parse feedback into structured issues"""
        issues = []
        lines = feedback.split('\n')
        current_issue = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.startswith(('1.', '2.', '3.', '4.', '5.', '-', '*')):
                if current_issue:
                    issues.append(current_issue)
                current_issue = {
                    "type": "general",
                    "description": line,
                    "severity": "medium"
                }
            elif line.lower().startswith(('error', 'issue', 'problem')):
                if current_issue:
                    issues.append(current_issue)
                current_issue = {
                    "type": "error",
                    "description": line,
                    "severity": "high"
                }
        
        if current_issue:
            issues.append(current_issue)
        
        return issues
    
    def _calculate_quality_score(self, issues: List[Dict]) -> float:
        """Calculate quality score based on issues"""
        if not issues:
            return 100.0
        
        severity_scores = {"high": 10, "medium": 5, "low": 2}
        total_deduction = sum(severity_scores.get(issue.get("severity", "medium"), 5) for issue in issues)
        
        score = max(0, 100 - total_deduction)
        return round(score, 1)
    
    def _extract_suggestions(self, feedback: str) -> List[str]:
        """Extract suggestions from feedback"""
        suggestions = []
        lines = feedback.split('\n')
        
        for line in lines:
            line = line.strip()
            if line.lower().startswith(('suggest', 'recommend', 'consider', 'try')):
                suggestions.append(line)
        
        return suggestions
    
    def _parse_suggestions(self, suggestions_text: str) -> List[Dict]:
        """Parse suggestions into structured format"""
        suggestions = []
        lines = suggestions_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or len(line) < 10:
                continue
            
            if any(keyword in line.lower() for keyword in ['suggest', 'improve', 'consider', 'change']):
                suggestions.append({
                    "type": "improvement",
                    "text": line,
                    "priority": "medium"
                })
        
        return suggestions[:10]  # Limit to top 10
    
    async def _identify_changes(self, original: str, improved: str) -> List[Dict]:
        """Identify specific changes between original and improved text"""
        prompt = f"""Compare these two versions of text and identify the key changes made.
        
        Original:
        {original}
        
        Improved:
        {improved}
        
        List the main changes in a structured format."""
        
        changes_text = await self.gemini.generate_text(prompt=prompt)
        
        changes = []
        for line in changes_text.split('\n'):
            line = line.strip()
            if line and (line.startswith(('-', '*', '1.', '2.')) or ':' in line):
                changes.append({"description": line})
        
        return changes
    
    async def _generate_suggestions(self, content: str, section_type: str) -> List[str]:
        """Generate suggestions for improving a section"""
        prompt = f"""Review this {section_type} section and provide 3-5 specific suggestions for improvement.
        
        Section:
        {content[:500]}...
        
        Provide concise, actionable suggestions."""
        
        suggestions_text = await self.gemini.generate_text(prompt=prompt)
        return [s.strip() for s in suggestions_text.split('\n') if s.strip() and len(s.strip()) > 10][:5]
    
    def get_word_count_statistics(self, text: str) -> Dict:
        """Get comprehensive word count and readability statistics"""
        words = text.split()
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        word_count = len(words)
        char_count = len(text)
        char_count_no_spaces = len(text.replace(' ', ''))
        sentence_count = len(sentences)
        paragraph_count = len(paragraphs)
        
        avg_words_per_sentence = word_count / sentence_count if sentence_count > 0 else 0
        avg_sentences_per_paragraph = sentence_count / paragraph_count if paragraph_count > 0 else 0
        
        # Reading time (average reading speed: 200 words per minute)
        reading_time_minutes = word_count / 200
        
        stats = {
            "word_count": word_count,
            "character_count": char_count,
            "character_count_no_spaces": char_count_no_spaces,
            "sentence_count": sentence_count,
            "paragraph_count": paragraph_count,
            "average_words_per_sentence": round(avg_words_per_sentence, 2),
            "average_sentences_per_paragraph": round(avg_sentences_per_paragraph, 2),
            "reading_time_minutes": round(reading_time_minutes, 2)
        }
        
        # Add readability scores if textstat is available
        if TEXTSTAT_AVAILABLE:
            try:
                stats["flesch_reading_ease"] = round(textstat.flesch_reading_ease(text), 2)
                stats["flesch_kincaid_grade"] = round(textstat.flesch_kincaid_grade(text), 2)
                stats["smog_index"] = round(textstat.smog_index(text), 2)
                stats["coleman_liau_index"] = round(textstat.coleman_liau_index(text), 2)
                stats["automated_readability_index"] = round(textstat.automated_readability_index(text), 2)
            except Exception:
                pass
        
        return stats
    
    async def analyze_tone(self, text: str) -> Dict:
        """Analyze the tone and formality level of text"""
        prompt = f"""Analyze the tone and formality level of the following academic text.
        
        Text:
        {text}
        
        Provide analysis of:
        1. Formality level (very formal, formal, moderately formal, informal)
        2. Tone characteristics (objective, subjective, neutral, etc.)
        3. Academic appropriateness
        4. Suggestions for tone adjustment if needed
        
        Format your response as structured analysis."""
        
        system_instruction = """You are an expert in academic writing style. Analyze the tone and formality
        of academic texts and provide specific, actionable feedback."""
        
        analysis_text = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        # Extract formality level
        formality_level = "moderately formal"
        if "very formal" in analysis_text.lower():
            formality_level = "very formal"
        elif "formal" in analysis_text.lower() and "very" not in analysis_text.lower():
            formality_level = "formal"
        elif "informal" in analysis_text.lower():
            formality_level = "informal"
        
        return {
            "analysis": analysis_text,
            "formality_level": formality_level,
            "recommendations": self._extract_tone_recommendations(analysis_text)
        }
    
    def _extract_tone_recommendations(self, analysis: str) -> List[str]:
        """Extract tone recommendations from analysis"""
        recommendations = []
        lines = analysis.split('\n')
        
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['suggest', 'recommend', 'consider', 'adjust', 'change']):
                if len(line) > 20:
                    recommendations.append(line)
        
        return recommendations[:5]
    
    async def provide_context_aware_suggestions(
        self,
        text: str,
        context: Optional[str] = None,
        section_type: Optional[str] = None
    ) -> List[Dict]:
        """Provide context-aware writing suggestions"""
        prompt = f"""Analyze the following text and provide specific, context-aware writing suggestions.
        
        Text:
        {text}
        """
        
        if context:
            prompt += f"\n\nContext from research:\n{context}"
        
        if section_type:
            prompt += f"\n\nSection type: {section_type}"
        
        prompt += """
        
        Focus on:
        1. Context-appropriate terminology
        2. Consistency with research context
        3. Section-specific improvements
        4. Academic writing conventions
        5. Clarity and precision
        
        Provide specific suggestions with location indicators."""
        
        system_instruction = """Provide context-aware, actionable writing suggestions that consider
        the research context and section type. Be specific about locations and improvements."""
        
        suggestions_text = await self.gemini.generate_text(
            prompt=prompt,
            system_instruction=system_instruction
        )
        
        return self._parse_context_suggestions(suggestions_text)
    
    def _parse_context_suggestions(self, suggestions_text: str) -> List[Dict]:
        """Parse context-aware suggestions"""
        suggestions = []
        lines = suggestions_text.split('\n')
        current_suggestion = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line indicates a new suggestion
            if any(marker in line for marker in ['•', '-', '*', '1.', '2.', '3.']):
                if current_suggestion:
                    suggestions.append(current_suggestion)
                
                # Extract location if mentioned
                location = None
                if 'sentence' in line.lower() or 'paragraph' in line.lower():
                    location_match = re.search(r'(sentence|paragraph)\s+(\d+)', line.lower())
                    if location_match:
                        location = f"{location_match.group(1)} {location_match.group(2)}"
                
                current_suggestion = {
                    "text": line,
                    "location": location,
                    "priority": "medium",
                    "type": "improvement"
                }
            elif current_suggestion and len(line) > 10:
                # Append to current suggestion
                current_suggestion["text"] += " " + line
        
        if current_suggestion:
            suggestions.append(current_suggestion)
        
        return suggestions[:15]  # Limit to top 15


# Singleton instance
writing_assistant = None


def get_writing_assistant() -> WritingAssistant:
    """Get or create writing assistant instance"""
    global writing_assistant
    if writing_assistant is None:
        writing_assistant = WritingAssistant()
    return writing_assistant


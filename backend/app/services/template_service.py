"""
Research paper template generation service
"""
from typing import Dict, Optional, List
from app.core.gemini_service import get_gemini_service


class TemplateService:
    """Service for generating research paper templates"""
    
    TEMPLATES = {
        "standard": {
            "sections": [
                "Title",
                "Abstract",
                "Introduction",
                "Literature Review",
                "Methodology",
                "Results",
                "Discussion",
                "Conclusion",
                "References"
            ]
        },
        "short": {
            "sections": [
                "Title",
                "Abstract",
                "Introduction",
                "Methods",
                "Results and Discussion",
                "Conclusion",
                "References"
            ]
        },
        "review": {
            "sections": [
                "Title",
                "Abstract",
                "Introduction",
                "Background",
                "Review of Literature",
                "Critical Analysis",
                "Gaps and Future Directions",
                "Conclusion",
                "References"
            ]
        },
        "case_study": {
            "sections": [
                "Title",
                "Abstract",
                "Introduction",
                "Case Description",
                "Methodology",
                "Analysis",
                "Discussion",
                "Conclusion",
                "References"
            ]
        }
    }
    
    async def generate_template(
        self,
        template_type: str = "standard",
        topic: Optional[str] = None,
        document_context: Optional[List[str]] = None
    ) -> Dict:
        """Generate a research paper template"""
        if template_type not in self.TEMPLATES:
            template_type = "standard"
        
        template = self.TEMPLATES[template_type].copy()
        
        # If topic provided, generate outline using AI
        if topic:
            gemini = get_gemini_service()
            context = "\n\n".join(document_context) if document_context else None
            
            prompt = f"""Create a detailed research paper outline for the following topic using a {template_type} paper structure.
            Provide detailed subsections for each major section.

            Topic: {topic}
            """
            
            system_instruction = """You are an expert academic researcher. Create well-structured research paper outlines following academic standards.
            Provide detailed subsections and guidance for each section."""
            
            detailed_outline = await gemini.generate_text(
                prompt=prompt,
                context=context,
                system_instruction=system_instruction
            )
            
            template["detailed_outline"] = detailed_outline
            template["topic"] = topic
        
        template["template_type"] = template_type
        return template
    
    async def generate_section_content(
        self,
        section: str,
        topic: str,
        document_context: Optional[List[str]] = None,
        previous_sections: Optional[List[str]] = None
    ) -> str:
        """Generate content for a specific section"""
        gemini = get_gemini_service()
        
        context = "\n\n".join(document_context) if document_context else None
        previous = "\n\n".join(previous_sections) if previous_sections else None
        
        prompt = f"""Write the {section} section for a research paper on the following topic.
        Make it comprehensive, well-structured, and academically rigorous.

        Topic: {topic}
        """
        
        if previous:
            prompt += f"\n\nPrevious sections:\n{previous}"
        
        system_instruction = f"""You are an expert academic writer. Write a high-quality {section} section for a research paper.
        Use formal academic language, include relevant details, and ensure proper structure."""
        
        return await gemini.generate_text(
            prompt=prompt,
            context=context,
            system_instruction=system_instruction
        )
    
    def get_available_templates(self) -> List[str]:
        """Get list of available template types"""
        return list(self.TEMPLATES.keys())
    
    def get_template_structure(self, template_type: str) -> Dict:
        """Get structure of a specific template"""
        if template_type not in self.TEMPLATES:
            raise ValueError(f"Unknown template type: {template_type}")
        return self.TEMPLATES[template_type]


# Singleton instance
template_service = None


def get_template_service() -> TemplateService:
    """Get or create template service instance"""
    global template_service
    if template_service is None:
        template_service = TemplateService()
    return template_service


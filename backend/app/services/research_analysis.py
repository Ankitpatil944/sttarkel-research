"""
Research analysis service
Provides data extraction, methodology analysis, visualization, and statistical analysis
"""
import re
import json
from typing import List, Dict, Optional
from app.core.gemini_service import get_gemini_service
from app.core.database import get_db


class ResearchAnalysisService:
    """Service for advanced research analysis"""
    
    def __init__(self):
        self.gemini = get_gemini_service()
    
    async def extract_data_from_paper(
        self,
        paper_content: str,
        data_types: Optional[List[str]] = None
    ) -> Dict:
        """Extract tables, figures, and data from paper"""
        if data_types is None:
            data_types = ["tables", "figures", "statistics", "results"]
        
        prompt = f"""Extract structured data from the following research paper.
        
        Paper content:
        {paper_content[:4000]}
        
        Extract and summarize:
        1. Tables (data, findings, comparisons)
        2. Figures (charts, graphs, visualizations mentioned)
        3. Statistical results (p-values, confidence intervals, effect sizes)
        4. Key numerical findings
        5. Experimental results
        
        Format your response as structured data extraction."""
        
        system_instruction = """You are an expert at extracting structured data from research papers.
        Identify tables, figures, and statistical results accurately."""
        
        try:
            extraction = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            # Parse extraction
            extracted_data = self._parse_extraction(extraction, data_types)
            
            return {
                "extraction": extraction,
                "tables": extracted_data.get("tables", []),
                "figures": extracted_data.get("figures", []),
                "statistics": extracted_data.get("statistics", []),
                "results": extracted_data.get("results", [])
            }
        except Exception as e:
            return {
                "error": f"Could not extract data: {str(e)}",
                "tables": [],
                "figures": [],
                "statistics": [],
                "results": []
            }
    
    def _parse_extraction(self, text: str, data_types: List[str]) -> Dict:
        """Parse extracted data from AI response"""
        extracted = {
            "tables": [],
            "figures": [],
            "statistics": [],
            "results": []
        }
        
        lines = text.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Identify section
            if 'table' in line.lower():
                current_section = "tables"
            elif 'figure' in line.lower() or 'chart' in line.lower() or 'graph' in line.lower():
                current_section = "figures"
            elif 'statistic' in line.lower() or 'p-value' in line.lower() or 'confidence' in line.lower():
                current_section = "statistics"
            elif 'result' in line.lower() or 'finding' in line.lower():
                current_section = "results"
            
            # Extract data
            if current_section and current_section in extracted:
                if any(marker in line for marker in ['•', '-', '*', '1.', '2.']):
                    extracted[current_section].append({
                        "description": line,
                        "type": current_section[:-1]  # Remove 's'
                    })
        
        return extracted
    
    async def analyze_methodology(
        self,
        paper_content: str
    ) -> Dict:
        """Analyze research methodology"""
        prompt = f"""Analyze the research methodology described in the following paper.
        
        Paper content:
        {paper_content[:3000]}
        
        Identify and analyze:
        1. Research design (experimental, observational, qualitative, quantitative, mixed)
        2. Data collection methods
        3. Sample size and characteristics
        4. Analysis procedures
        5. Statistical methods used
        6. Ethical considerations
        7. Limitations and potential biases
        
        Provide structured methodology analysis."""
        
        system_instruction = """You are an expert research methodologist. Analyze research methodologies
        in academic papers and provide detailed, structured analysis."""
        
        try:
            analysis = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            return {
                "analysis": analysis,
                "methodology_type": self._identify_methodology_type(analysis),
                "key_methods": self._extract_key_methods(analysis),
                "limitations": self._extract_limitations(analysis)
            }
        except Exception as e:
            return {
                "error": f"Could not analyze methodology: {str(e)}",
                "analysis": None
            }
    
    def _identify_methodology_type(self, analysis: str) -> str:
        """Identify primary methodology type"""
        analysis_lower = analysis.lower()
        
        if any(word in analysis_lower for word in ['experimental', 'randomized', 'control']):
            return "experimental"
        elif any(word in analysis_lower for word in ['observational', 'survey', 'cross-sectional']):
            return "observational"
        elif any(word in analysis_lower for word in ['qualitative', 'interview', 'case study']):
            return "qualitative"
        elif any(word in analysis_lower for word in ['quantitative', 'statistical', 'numerical']):
            return "quantitative"
        elif any(word in analysis_lower for word in ['mixed', 'both']):
            return "mixed methods"
        else:
            return "unclear"
    
    def _extract_key_methods(self, analysis: str) -> List[str]:
        """Extract key methodological approaches"""
        methods = []
        lines = analysis.split('\n')
        
        method_keywords = ['method', 'approach', 'technique', 'procedure', 'design', 'analysis']
        
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in method_keywords):
                if len(line) > 20 and len(line) < 200:
                    methods.append(line)
        
        return methods[:10]
    
    def _extract_limitations(self, analysis: str) -> List[str]:
        """Extract methodology limitations"""
        limitations = []
        lines = analysis.split('\n')
        
        for line in lines:
            line = line.strip()
            if 'limitation' in line.lower() or 'bias' in line.lower() or 'constraint' in line.lower():
                if len(line) > 20:
                    limitations.append(line)
        
        return limitations[:5]
    
    async def suggest_methodology(
        self,
        research_question: str,
        research_type: Optional[str] = None
    ) -> Dict:
        """Suggest appropriate research methodology"""
        prompt = f"""Suggest an appropriate research methodology for the following research question.
        
        Research question: {research_question}
        
        Provide:
        1. Recommended research design
        2. Data collection methods
        3. Sample size considerations
        4. Analysis approach
        5. Potential challenges and solutions
        
        Format as structured methodology recommendation."""
        
        system_instruction = """You are an expert research methodologist. Suggest appropriate methodologies
        for research questions, considering best practices and feasibility."""
        
        try:
            suggestion = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            return {
                "suggestion": suggestion,
                "recommended_design": self._extract_design(suggestion),
                "key_considerations": self._extract_considerations(suggestion)
            }
        except Exception as e:
            return {
                "error": f"Could not suggest methodology: {str(e)}",
                "suggestion": None
            }
    
    def _extract_design(self, text: str) -> str:
        """Extract recommended research design"""
        text_lower = text.lower()
        
        if 'experimental' in text_lower:
            return "Experimental"
        elif 'observational' in text_lower:
            return "Observational"
        elif 'qualitative' in text_lower:
            return "Qualitative"
        elif 'quantitative' in text_lower:
            return "Quantitative"
        elif 'mixed' in text_lower:
            return "Mixed Methods"
        else:
            return "To be determined"
    
    def _extract_considerations(self, text: str) -> List[str]:
        """Extract key considerations"""
        considerations = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['consider', 'important', 'note', 'should', 'must']):
                if len(line) > 20:
                    considerations.append(line)
        
        return considerations[:5]
    
    async def generate_hypothesis(
        self,
        research_topic: str,
        context: Optional[str] = None
    ) -> Dict:
        """Generate research hypotheses"""
        prompt = f"""Generate research hypotheses for the following research topic.
        
        Topic: {research_topic}
        """
        
        if context:
            prompt += f"\n\nContext: {context}"
        
        prompt += """
        
        Generate:
        1. Main research hypothesis
        2. Alternative hypotheses (if applicable)
        3. Null hypothesis
        4. Testable predictions
        
        Format as structured hypotheses."""
        
        system_instruction = """You are an expert at formulating research hypotheses. Generate clear,
        testable hypotheses for research topics."""
        
        try:
            hypotheses = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            return {
                "hypotheses": hypotheses,
                "main_hypothesis": self._extract_main_hypothesis(hypotheses),
                "testable_predictions": self._extract_predictions(hypotheses)
            }
        except Exception as e:
            return {
                "error": f"Could not generate hypotheses: {str(e)}",
                "hypotheses": None
            }
    
    def _extract_main_hypothesis(self, text: str) -> str:
        """Extract main hypothesis"""
        lines = text.split('\n')
        for line in lines:
            if 'main' in line.lower() or 'primary' in line.lower() or 'hypothesis' in line.lower():
                if len(line) > 20:
                    return line.strip()
        return "Not specified"
    
    def _extract_predictions(self, text: str) -> List[str]:
        """Extract testable predictions"""
        predictions = []
        lines = text.split('\n')
        
        for line in lines:
            if 'prediction' in line.lower() or 'expect' in line.lower() or 'predict' in line.lower():
                if len(line) > 20:
                    predictions.append(line.strip())
        
        return predictions[:5]
    
    async def generate_research_question(
        self,
        research_topic: str,
        context: Optional[str] = None
    ) -> List[str]:
        """Generate research questions"""
        prompt = f"""Generate specific, researchable questions for the following research topic.
        
        Topic: {research_topic}
        """
        
        if context:
            prompt += f"\n\nContext: {context}"
        
        prompt += """
        
        Generate 3-5 well-formulated research questions that are:
        1. Specific and clear
        2. Researchable and testable
        3. Relevant to the topic
        4. Appropriate for academic research
        
        Format as numbered list."""
        
        system_instruction = """You are an expert at formulating research questions. Generate clear,
        specific, and researchable questions."""
        
        try:
            questions_text = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            # Extract questions
            questions = []
            lines = questions_text.split('\n')
            for line in lines:
                line = line.strip()
                if re.match(r'^\d+[\.\)]\s+', line) or line.startswith('?'):
                    question = re.sub(r'^\d+[\.\)]\s+', '', line)
                    if question and len(question) > 10:
                        questions.append(question)
            
            return questions[:5]
        except Exception as e:
            return []
    
    async def perform_statistical_analysis(
        self,
        data_description: str,
        analysis_type: Optional[str] = None
    ) -> Dict:
        """Suggest statistical analysis approaches"""
        prompt = f"""Suggest appropriate statistical analysis methods for the following data and research context.
        
        Data description:
        {data_description}
        
        Suggest:
        1. Appropriate statistical tests
        2. Analysis procedures
        3. Software recommendations
        4. Interpretation guidelines
        
        Format as structured analysis recommendations."""
        
        system_instruction = """You are an expert statistician. Suggest appropriate statistical analysis
        methods based on data characteristics and research questions."""
        
        try:
            analysis = await self.gemini.generate_text(
                prompt=prompt,
                system_instruction=system_instruction
            )
            
            return {
                "analysis": analysis,
                "recommended_tests": self._extract_tests(analysis),
                "software_suggestions": self._extract_software(analysis)
            }
        except Exception as e:
            return {
                "error": f"Could not suggest statistical analysis: {str(e)}",
                "analysis": None
            }
    
    def _extract_tests(self, text: str) -> List[str]:
        """Extract recommended statistical tests"""
        tests = []
        test_keywords = ['test', 'analysis', 'regression', 'anova', 't-test', 'chi-square', 'correlation']
        
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in test_keywords):
                if len(line) > 15:
                    tests.append(line)
        
        return tests[:10]
    
    def _extract_software(self, text: str) -> List[str]:
        """Extract software recommendations"""
        software = []
        software_names = ['r', 'python', 'spss', 'stata', 'sas', 'excel', 'matlab', 'jmp']
        
        text_lower = text.lower()
        for sw in software_names:
            if sw in text_lower:
                software.append(sw.title())
        
        return list(set(software))


# Singleton instance
research_analysis_service = None


def get_research_analysis_service() -> ResearchAnalysisService:
    """Get or create research analysis service instance"""
    global research_analysis_service
    if research_analysis_service is None:
        research_analysis_service = ResearchAnalysisService()
    return research_analysis_service


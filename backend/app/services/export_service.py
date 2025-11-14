"""
Export service for research papers
Supports Word, PDF, and LaTeX export formats
"""
import os
from typing import Dict, Optional
from datetime import datetime
from io import BytesIO
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


class ExportService:
    """Service for exporting research papers to various formats"""
    
    def export_to_word(
        self,
        title: str,
        author: str,
        sections: Dict[str, str],
        metadata: Optional[Dict] = None
    ) -> BytesIO:
        """Export paper to Word format (.docx)"""
        doc = Document()
        
        # Title
        title_para = doc.add_heading(title, 0)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Author
        if author:
            author_para = doc.add_paragraph(author)
            author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            author_para.runs[0].font.size = Pt(12)
        
        # Date
        if metadata and metadata.get("date"):
            date_para = doc.add_paragraph(metadata["date"])
            date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            date_para = doc.add_paragraph(datetime.now().strftime("%B %d, %Y"))
            date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_page_break()
        
        # Abstract
        if "abstract" in sections:
            doc.add_heading("Abstract", 1)
            doc.add_paragraph(sections["abstract"])
            doc.add_paragraph()  # Spacing
        
        # Keywords
        if metadata and metadata.get("keywords"):
            doc.add_heading("Keywords", 1)
            keywords_text = ", ".join(metadata["keywords"])
            doc.add_paragraph(keywords_text)
            doc.add_paragraph()
        
        # Table of Contents (if multiple sections)
        if len(sections) > 3:
            doc.add_heading("Table of Contents", 1)
            for section_name in sections.keys():
                if section_name != "abstract":
                    doc.add_paragraph(section_name.title(), style='List Bullet')
            doc.add_page_break()
        
        # Main sections
        section_order = ["introduction", "methods", "results", "discussion", "conclusion", "references"]
        
        for section_name in section_order:
            if section_name in sections:
                doc.add_heading(section_name.title(), 1)
                # Split content into paragraphs
                paragraphs = sections[section_name].split('\n\n')
                for para_text in paragraphs:
                    if para_text.strip():
                        doc.add_paragraph(para_text.strip())
                doc.add_paragraph()  # Spacing
        
        # Add any remaining sections
        for section_name, content in sections.items():
            if section_name not in section_order and section_name != "abstract":
                doc.add_heading(section_name.title(), 1)
                paragraphs = content.split('\n\n')
                for para_text in paragraphs:
                    if para_text.strip():
                        doc.add_paragraph(para_text.strip())
                doc.add_paragraph()
        
        # Save to BytesIO
        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output
    
    def export_to_pdf(
        self,
        title: str,
        author: str,
        sections: Dict[str, str],
        metadata: Optional[Dict] = None
    ) -> BytesIO:
        """Export paper to PDF format"""
        if not REPORTLAB_AVAILABLE:
            raise ImportError("reportlab is required for PDF export")
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=1*inch, bottomMargin=1*inch)
        
        styles = getSampleStyleSheet()
        story = []
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=RGBColor(0, 0, 0),
            spaceAfter=12,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=RGBColor(0, 0, 0),
            spaceAfter=12,
            spaceBefore=12
        )
        
        # Title
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Author
        if author:
            story.append(Paragraph(author, styles['Normal']))
            story.append(Spacer(1, 0.1*inch))
        
        # Date
        date_text = metadata.get("date") if metadata and metadata.get("date") else datetime.now().strftime("%B %d, %Y")
        story.append(Paragraph(date_text, styles['Normal']))
        story.append(PageBreak())
        
        # Abstract
        if "abstract" in sections:
            story.append(Paragraph("Abstract", heading_style))
            story.append(Paragraph(sections["abstract"], styles['Normal']))
            story.append(Spacer(1, 0.2*inch))
        
        # Keywords
        if metadata and metadata.get("keywords"):
            story.append(Paragraph("Keywords", heading_style))
            keywords_text = ", ".join(metadata["keywords"])
            story.append(Paragraph(keywords_text, styles['Normal']))
            story.append(Spacer(1, 0.2*inch))
        
        # Main sections
        section_order = ["introduction", "methods", "results", "discussion", "conclusion", "references"]
        
        for section_name in section_order:
            if section_name in sections:
                story.append(Paragraph(section_name.title(), heading_style))
                paragraphs = sections[section_name].split('\n\n')
                for para_text in paragraphs:
                    if para_text.strip():
                        story.append(Paragraph(para_text.strip(), styles['Normal']))
                story.append(Spacer(1, 0.1*inch))
        
        # Add remaining sections
        for section_name, content in sections.items():
            if section_name not in section_order and section_name != "abstract":
                story.append(Paragraph(section_name.title(), heading_style))
                paragraphs = content.split('\n\n')
                for para_text in paragraphs:
                    if para_text.strip():
                        story.append(Paragraph(para_text.strip(), styles['Normal']))
                story.append(Spacer(1, 0.1*inch))
        
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def export_to_latex(
        self,
        title: str,
        author: str,
        sections: Dict[str, str],
        metadata: Optional[Dict] = None
    ) -> str:
        """Export paper to LaTeX format"""
        latex = []
        
        # Document class
        latex.append("\\documentclass[12pt,a4paper]{article}")
        latex.append("\\usepackage[utf8]{inputenc}")
        latex.append("\\usepackage{amsmath}")
        latex.append("\\usepackage{amsfonts}")
        latex.append("\\usepackage{amssymb}")
        latex.append("\\usepackage{graphicx}")
        latex.append("\\usepackage{hyperref}")
        latex.append("\\usepackage{geometry}")
        latex.append("\\geometry{margin=1in}")
        latex.append("")
        latex.append("\\begin{document}")
        latex.append("")
        
        # Title
        latex.append("\\title{" + title.replace("&", "\\&") + "}")
        latex.append("\\author{" + author.replace("&", "\\&") + "}")
        if metadata and metadata.get("date"):
            latex.append("\\date{" + metadata["date"] + "}")
        else:
            latex.append("\\date{\\today}")
        latex.append("")
        latex.append("\\maketitle")
        latex.append("")
        
        # Abstract
        if "abstract" in sections:
            latex.append("\\begin{abstract}")
            latex.append(sections["abstract"].replace("&", "\\&").replace("%", "\\%").replace("$", "\\$"))
            latex.append("\\end{abstract}")
            latex.append("")
        
        # Keywords
        if metadata and metadata.get("keywords"):
            latex.append("\\textbf{Keywords:} " + ", ".join(metadata["keywords"]))
            latex.append("")
        
        # Main sections
        section_order = ["introduction", "methods", "results", "discussion", "conclusion", "references"]
        
        for section_name in section_order:
            if section_name in sections:
                latex.append("\\section{" + section_name.title() + "}")
                content = sections[section_name].replace("&", "\\&").replace("%", "\\%").replace("$", "\\$")
                paragraphs = content.split('\n\n')
                for para in paragraphs:
                    if para.strip():
                        latex.append(para.strip())
                        latex.append("")
        
        # Remaining sections
        for section_name, content in sections.items():
            if section_name not in section_order and section_name != "abstract":
                latex.append("\\section{" + section_name.title() + "}")
                content_escaped = content.replace("&", "\\&").replace("%", "\\%").replace("$", "\\$")
                paragraphs = content_escaped.split('\n\n')
                for para in paragraphs:
                    if para.strip():
                        latex.append(para.strip())
                        latex.append("")
        
        latex.append("\\end{document}")
        
        return "\n".join(latex)


# Singleton instance
export_service = None


def get_export_service() -> ExportService:
    """Get or create export service instance"""
    global export_service
    if export_service is None:
        export_service = ExportService()
    return export_service


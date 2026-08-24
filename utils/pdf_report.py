from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


import os

def generate_pdf_report(analysis: dict) -> str:
    if os.getenv("VERCEL"):
        output_dir = Path("/tmp/uploads")
    else:
        output_dir = Path("static/uploads")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "career_report.pdf"
    doc = SimpleDocTemplate(str(output_path), pagesize=letter)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1E293B"),
    )
    heading_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#2563EB"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = styles["Normal"]

    story = []

    story.append(Paragraph("AI Career Mentor Report", title_style))
    story.append(Spacer(1, 14))
    
    candidate_name = analysis.get("result", {}).get("full_name", "User")
    candidate_email = analysis.get("result", {}).get("email", "N/A")
    ats_score = analysis.get("ats_score", 78)
    career_title = analysis.get("career", {}).get("title", "Data Scientist") if isinstance(analysis.get("career"), dict) else analysis.get("career", "Data Scientist")

    story.append(Paragraph(f"<b>Candidate:</b> {candidate_name}", body_style))
    story.append(Paragraph(f"<b>Email:</b> {candidate_email}", body_style))
    story.append(Paragraph(f"<b>ATS Score:</b> {ats_score}%", body_style))
    story.append(Paragraph(f"<b>Recommended Career:</b> {career_title}", body_style))
    story.append(Spacer(1, 14))

    story.append(Paragraph("Skills Overview", heading_style))
    skills_found = ", ".join(analysis.get("result", {}).get("skills", [])) or "None detected"
    missing_skills = ", ".join(analysis.get("missing", [])) or "None"
    
    data = [
        ["Skills Found", "Missing Skills"],
        [Paragraph(skills_found, body_style), Paragraph(missing_skills, body_style)]
    ]
    table = Table(data, colWidths=[240, 240])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.append(Spacer(1, 14))
    
    story.append(Paragraph("Learning Roadmap", heading_style))
    for step in analysis.get("roadmap", [])[:5]:
        step_num = step.get("step", "")
        step_title = step.get("title", "")
        story.append(Paragraph(f"• <b>Step {step_num}:</b> {step_title}", body_style))
        
    doc.build(story)
    return str(output_path)


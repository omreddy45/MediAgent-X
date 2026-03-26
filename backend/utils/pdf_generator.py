"""
PDF Generator Utility
─────────────────────
Part of MediAgent-X multi-agent healthcare system.
Uses ReportLab to generate professional, downloadable PDF reports from the ReportAgent payload.
"""

import os
from datetime import datetime
from typing import Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from config.settings import get_settings

def generate_consultation_pdf(payload: Dict[str, Any], consultation_id: str) -> str:
    """
    Generates a PDF report from the ReportAgent payload.
    
    Args:
        payload: The JSON output from ReportAgent.
        consultation_id: Unique ID for the report.
        
    Returns:
        Absolute path to the generated PDF file.
    """
    settings = get_settings()
    
    # Ensure reports directory exists
    reports_dir = os.path.join(settings.upload_path, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = os.path.join(reports_dir, f"MediAgentX_Report_{consultation_id}_{timestamp}.pdf")
    
    doc = SimpleDocTemplate(
        file_path, 
        pagesize=letter,
        rightMargin=40, 
        leftMargin=40, 
        topMargin=40, 
        bottomMargin=40
    )
    
    Story = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'TitleStyle', 
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=20,
        alignment=1 # Center
    )
    
    section_style = ParagraphStyle(
        'SectionStyle',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor("#2B6CB0"),
        spaceBefore=15,
        spaceAfter=10
    )
    
    normal_style = styles["Normal"]
    normal_style.fontSize = 11
    normal_style.spaceAfter = 6
    
    bullet_style = ParagraphStyle(
        'BulletStyle',
        parent=normal_style,
        leftIndent=20,
        bulletIndent=10
    )
    
    warning_style = ParagraphStyle(
        'WarningStyle',
        parent=normal_style,
        textColor=colors.darkred,
        backColor=colors.HexColor("#FED7D7"),
        borderPadding=10,
        spaceBefore=10,
        spaceAfter=10
    )
    
    disclaimer_style = ParagraphStyle(
        'DisclaimerStyle',
        parent=normal_style,
        fontSize=12,
        textColor=colors.white,
        backColor=colors.HexColor("#E53E3E"),
        alignment=1,
        borderPadding=15,
        spaceBefore=20
    )

    # ── Header ──
    Story.append(Paragraph("MediAgent-X Consultation Report", title_style))
    Story.append(Paragraph(f"<b>Report ID:</b> {consultation_id} | <b>Date:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}", normal_style))
    Story.append(Spacer(1, 10))
    Story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey, spaceAfter=20))

    # ── 1. Patient Profile ──
    patient = payload.get("patient_summary", {})
    Story.append(Paragraph("1. Patient Profile", section_style))
    
    p_data = [
        ["Patient Name:", patient.get("name", "Unknown")],
        ["Age:", str(patient.get("age", "Unknown")) + f" ({patient.get('age_group', 'adult').title()})"],
        ["Medical History:", ", ".join(patient.get("medical_history", [])) if patient.get("medical_history") else "None reported"],
        ["Medications:", ", ".join(patient.get("current_medications", [])) if patient.get("current_medications") else "None reported"],
        ["Allergies:", ", ".join(patient.get("allergies", [])) if patient.get("allergies") else "None reported"],
        ["Symptoms:", ", ".join(payload.get("symptoms", []))]
    ]
    
    # Wrap text in paragraphs for the table
    for i in range(len(p_data)):
        p_data[i][0] = Paragraph(f"<b>{p_data[i][0]}</b>", normal_style)
        p_data[i][1] = Paragraph(p_data[i][1], normal_style)

    t = Table(p_data, colWidths=[120, 380])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor("#E2E8F0")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    Story.append(t)
    Story.append(Spacer(1, 15))

    # ── 2. Diagnostic Analysis ──
    Story.append(Paragraph("2. Diagnostic Analysis", section_style))
    
    conditions = payload.get("conditions", [])
    if conditions:
        Story.append(Paragraph("Potential conditions identified based on symptoms and history:", normal_style))
        for c in conditions:
            Story.append(Paragraph(f"• {c}", bullet_style))
    else:
        Story.append(Paragraph("No specific conditions could be identified with high confidence.", normal_style))
        
    # Risk Level
    risk_level = payload.get("risk_level", "UNKNOWN")
    risk_color = "#E53E3E" if risk_level in ["CRITICAL", "HIGH"] else ("#DD6B20" if risk_level == "MODERATE" else "#38A169")
    Story.append(Spacer(1, 10))
    Story.append(Paragraph(
        f"<b>Assessed Risk Level: <span color='{risk_color}'>{risk_level}</span></b>", 
        normal_style
    ))
    Story.append(Spacer(1, 10))

    # ── 3. Explainability (WHY) ──
    Story.append(Paragraph("3. Clinical Reasoning & Explainability", section_style))
    explanations = payload.get("explanation", [])
    if explanations:
        for ex in explanations:
            # Highlight WHY and WHY AVOID
            formatted_ex = ex.replace("WHY AVOID", "<b><font color='red'>WHY AVOID</font></b>")
            formatted_ex = formatted_ex.replace("WHY", "<b><font color='green'>WHY</font></b>")
            Story.append(Paragraph(f"• {formatted_ex}", bullet_style))
    else:
        Story.append(Paragraph("Explanation data unavailable.", normal_style))
        
    Story.append(Spacer(1, 5))
    Story.append(Paragraph(f"<b>Age Consideration:</b> {payload.get('age_consideration', '')}", normal_style))
    Story.append(Spacer(1, 10))

    # ── 4. Treatment Recommendations ──
    Story.append(Paragraph("4. Treatment Plan", section_style))
    treatments = payload.get("treatment", [])
    if treatments:
        for t in treatments:
            Story.append(Paragraph(f"• {t}", bullet_style))
    else:
        Story.append(Paragraph("No specific treatments recommended. Monitor symptoms.", normal_style))
        
    Story.append(Spacer(1, 10))
    
    # ── 5. Safety & Avoid ──
    avoid_list = payload.get("avoid", [])
    if avoid_list:
        Story.append(Paragraph("5. Contraindicated Medications (DO NOT USE)", section_style))
        warning_text = "<b>WARNING:</b> The following medications are clinically unsafe based on drug interactions, disease history, or age: " + ", ".join(avoid_list)
        Story.append(Paragraph(warning_text, warning_style))
        Story.append(Spacer(1, 10))

    # ── 6. Doctor Recommendation ──
    Story.append(Paragraph("6. Next Steps", section_style))
    Story.append(Paragraph(f"<b>{payload.get('doctor_recommendation', 'Consult a healthcare professional.')}</b>", normal_style))
    Story.append(Spacer(1, 15))

    # ── Disclaimer ──
    Story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey, spaceBefore=20, spaceAfter=20))
    
    default_disclaimer = "⚠️ This is not a medical diagnosis. Please consult a doctor."
    Story.append(Paragraph(payload.get("disclaimer", default_disclaimer), disclaimer_style))

    # Build PDF
    doc.build(Story)
    
    return file_path

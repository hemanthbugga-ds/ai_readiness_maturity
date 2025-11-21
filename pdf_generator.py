"""
Professional PDF Report Generator for AI Maturity Assessment
Enhanced design with DataBeat branding and navy blue theme
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from io import BytesIO
from datetime import datetime
import requests
from PIL import Image as PILImage
import io


def download_logo() -> BytesIO:
    """Download DataBeat logo from URL"""
    try:
        logo_url = "https://databeat.io/wp-content/uploads/2025/05/DataBeat-Mediamint-Logo-1-1.png"
        response = requests.get(logo_url, timeout=10)
        if response.status_code == 200:
            return BytesIO(response.content)
    except:
        pass
    return None


def create_gantt_chart(roadmap_data, navy_blue):
    """
    Create a clean Gantt chart visualization from roadmap data

    Args:
        roadmap_data: List of phases with timeframes and initiatives
        navy_blue: Navy blue color for styling

    Returns:
        List of ReportLab flowables for the Gantt chart
    """
    elements = []

    # Parse timeframes to get month ranges
    phases_with_times = []
    for phase in roadmap_data:
        timeframe = phase.get('timeframe', '')
        # Extract start and end months (e.g., "Months 0-6" -> 0, 6)
        try:
            months_part = timeframe.replace('Months', '').replace('Month', '').strip()
            start, end = map(int, months_part.split('-'))
            phases_with_times.append({
                'name': phase.get('name', ''),
                'timeframe': timeframe,
                'start': start,
                'end': end
            })
        except:
            # Fallback if parsing fails
            phases_with_times.append({
                'name': phase.get('name', ''),
                'timeframe': timeframe,
                'start': 0,
                'end': 6
            })

    # Calculate chart dimensions
    total_months = max([p['end'] for p in phases_with_times])
    timeline_width = 4.5*inch
    month_width = timeline_width / total_months

    # Create timeline header
    timeline_labels = []
    for i in range(0, total_months + 1, 3):
        timeline_labels.append(f"M{i}")

    # Build Gantt chart as a table with phase names on left, bars on right
    gantt_data = []

    # Header row with timeline
    header_row = ['Phase', 'Timeframe'] + timeline_labels
    gantt_data.append(header_row)

    # Create each phase row
    for phase_info in phases_with_times:
        # Calculate which cells the bar spans
        start_cell = int(phase_info['start'] / 3)  # Which timeline cell to start
        duration_cells = int((phase_info['end'] - phase_info['start']) / 3)  # How many cells to span

        # Create row with phase name, timeframe, and empty cells for timeline
        row = [
            Paragraph(f"<b>{phase_info['name']}</b>",
                     ParagraphStyle('phase', fontSize=9, textColor=navy_blue)),
            phase_info['timeframe']
        ]

        # Add empty cells and the colored bar
        for i in range(len(timeline_labels)):
            if i >= start_cell and i < start_cell + duration_cells:
                row.append('█' * 3)  # Bar segment
            else:
                row.append('')

        gantt_data.append(row)

    # Create the table
    col_widths = [1.5*inch, 0.8*inch] + [month_width * 3] * len(timeline_labels)
    gantt_table = Table(gantt_data, colWidths=col_widths, rowHeights=[0.3*inch] * len(gantt_data))

    # Style the table
    style_commands = [
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8F0FF')),
        ('TEXTCOLOR', (0, 0), (-1, 0), navy_blue),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),

        # Phase name column
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),
        ('VALIGN', (0, 1), (0, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 1), (0, -1), 5),

        # Timeframe column
        ('ALIGN', (1, 1), (1, -1), 'CENTER'),
        ('VALIGN', (1, 1), (1, -1), 'MIDDLE'),
        ('FONTSIZE', (1, 1), (1, -1), 8),
        ('TEXTCOLOR', (1, 1), (1, -1), colors.HexColor('#666666')),

        # Timeline columns (bars)
        ('ALIGN', (2, 1), (-1, -1), 'CENTER'),
        ('VALIGN', (2, 1), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (2, 1), (-1, -1), 12),
        ('TEXTCOLOR', (2, 1), (-1, -1), navy_blue),

        # Grid
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#D4E4FF')),
        ('BOX', (0, 0), (-1, -1), 1, navy_blue),
    ]

    gantt_table.setStyle(TableStyle(style_commands))

    elements.append(gantt_table)
    elements.append(Spacer(1, 0.3*inch))

    return elements


def add_page_number(canvas, doc):
    """
    Add page numbers to each page (e.g., 1/3, 2/3)
    """
    page_num = canvas.getPageNumber()
    text = f"{page_num}/{doc.page}"
    canvas.saveState()
    canvas.setFont('Helvetica', 9)
    canvas.setFillColor(colors.HexColor('#999999'))
    canvas.drawCentredString(letter[0] / 2, 30, text)
    canvas.restoreState()


def generate_pdf_report(results: dict) -> bytes:
    """
    Generate a professional PDF report with DataBeat branding

    Args:
        results: Assessment results dictionary

    Returns:
        PDF file as bytes
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=50,
        leftMargin=50,
        topMargin=40,
        bottomMargin=50
    )

    elements = []
    styles = getSampleStyleSheet()

    # Navy blue color scheme
    navy_blue = colors.HexColor('#202A44')
    navy_light = colors.HexColor('#344266')
    navy_accent = colors.HexColor('#4A5A88')
    text_gray = colors.HexColor('#555555')

    # ==================== HEADER WITH LOGO ====================
    try:
        logo_buffer = download_logo()
        if logo_buffer:
            logo = Image(logo_buffer, width=2*inch, height=0.5*inch)
            logo.hAlign = 'LEFT'
            elements.append(logo)
            elements.append(Spacer(1, 0.2*inch))
    except:
        pass  # Continue without logo if download fails

    # ==================== TITLE SECTION ====================
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=navy_blue,
        spaceAfter=10,
        spaceBefore=20,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        leading=34
    )

    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=navy_blue,  # Blue color for company name
        spaceAfter=5,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )

    date_style = ParagraphStyle(
        'DateStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.black,  # Black for date
        alignment=TA_CENTER,
        spaceAfter=30
    )

    elements.append(Paragraph("AI Readiness & Maturity Assessment", title_style))
    elements.append(Paragraph(f"<font color='#202A44'>{results['company_name']}</font>", subtitle_style))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", date_style))

    # Navy blue divider line
    line_table = Table([['']], colWidths=[7*inch])
    line_table.setStyle(TableStyle([
        ('LINEABOVE', (0, 0), (-1, 0), 2, navy_blue),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(line_table)
    elements.append(Spacer(1, 0.2*inch))

    # ==================== SCORE SUMMARY BOXES ====================
    # Create centered paragraph styles for score boxes
    score_para_style = ParagraphStyle(
        'ScorePara',
        alignment=TA_CENTER,
        leading=20,
        spaceAfter=0,
        spaceBefore=0
    )

    score_data = [
        [
            Paragraph(f"<font size=22 color='white'><b>{results['final_score']}</b></font><br/><font size=10 color='white'>Final Score</font>",
                     score_para_style),
            '',  # Empty cell for gap
            Paragraph(f"<font size=22 color='white'><b>{results['maturity_tag']}</b></font><br/><font size=10 color='white'>Maturity Level</font>",
                     score_para_style)
        ]
    ]

    # Create boxes with visible gap (3 columns: box, gap, box)
    score_table = Table(score_data, colWidths=[3.2*inch, 0.3*inch, 3.2*inch], rowHeights=[1.2*inch], hAlign='CENTER')
    score_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), navy_blue),
        ('BACKGROUND', (2, 0), (2, 0), navy_blue),
        ('ALIGN', (0, 0), (0, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'CENTER'),
        ('VALIGN', (0, 0), (0, 0), 'MIDDLE'),
        ('VALIGN', (2, 0), (2, 0), 'MIDDLE'),
        ('BOX', (0, 0), (0, 0), 2, navy_blue),
        ('BOX', (2, 0), (2, 0), 2, navy_blue),
        ('LEFTPADDING', (0, 0), (0, 0), 10),
        ('RIGHTPADDING', (0, 0), (0, 0), 10),
        ('LEFTPADDING', (2, 0), (2, 0), 10),
        ('RIGHTPADDING', (2, 0), (2, 0), 10),
        ('ROUNDEDCORNERS', [10, 10, 10, 10]),
    ]))

    elements.append(score_table)
    elements.append(Spacer(1, 0.1*inch))

    # Sub-scores
    subscore_text = f"<font size=9 color='black'>Questionnaire Score: {results['questionnaire_score']}/100  •  Web Search Score: {results['web_score']}/100</font>"
    subscore_para = Paragraph(subscore_text, ParagraphStyle('center', alignment=TA_CENTER))
    elements.append(subscore_para)
    elements.append(Spacer(1, 0.2*inch))

    # ==================== CALL TO ACTION (MOVED HERE) ====================
    cta_style = ParagraphStyle(
        'CTAStyle',
        parent=styles['Normal'],
        fontSize=10,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceAfter=10,
        leading=15
    )

    cta_box_data = [[
        Paragraph(
            "<b><font size=11 color='#202A44'>Want a More Comprehensive Assessment?</font></b><br/><br/>"
            "Get deeper insights and actionable strategies with our full AI maturity analysis.<br/>"
            "<i><font color='#FFA500'><b><link href='https://ai-maturity.streamlit.app/' color='#FFA500'>DataBeat's detailed questionnaire</link></b></font></i>",
            cta_style
        )
    ]]

    cta_box = Table(cta_box_data, colWidths=[6.5*inch])
    cta_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#E8F0FF')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 20),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 20),
        ('BOX', (0, 0), (-1, -1), 2, navy_blue),
        ('ROUNDEDCORNERS', [8, 8, 8, 8]),
    ]))

    elements.append(cta_box)
    elements.append(Spacer(1, 0.3*inch))

    # ==================== SECTION STYLES ====================
    section_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=navy_blue,
        spaceAfter=12,
        spaceBefore=15,
        fontName='Helvetica-Bold',
        borderPadding=(0, 0, 0, 5),
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=10,
        alignment=TA_JUSTIFY,
        spaceAfter=10,
        leading=14,
        textColor=colors.black
    )

    bullet_style = ParagraphStyle(
        'BulletStyle',
        parent=styles['BodyText'],
        fontSize=10,
        alignment=TA_LEFT,
        spaceAfter=8,
        leading=14,
        leftIndent=20,
        textColor=colors.black
    )

    # ==================== PAGE 1: EXECUTIVE SUMMARY ====================
    elements.append(Paragraph("Executive Summary", section_style))
    elements.append(Paragraph(results['summary'], body_style))
    elements.append(Spacer(1, 0.2*inch))

    # ==================== PAGE 2: KEY STRENGTHS & OPPORTUNITIES ====================
    elements.append(PageBreak())  # New page for strengths and opportunities

    elements.append(Paragraph("Key Strengths", section_style))

    for idx, strength in enumerate(results['strengths'], 1):
        bullet = Paragraph(f"<b>{idx}.</b> {strength}", bullet_style)
        elements.append(bullet)

    elements.append(Spacer(1, 0.2*inch))

    # ==================== GROWTH OPPORTUNITIES ====================
    elements.append(Paragraph("Growth Opportunities", section_style))

    for idx, opportunity in enumerate(results['opportunities'], 1):
        bullet = Paragraph(f"<b>{idx}.</b> {opportunity}", bullet_style)
        elements.append(bullet)

    elements.append(Spacer(1, 0.3*inch))

    # ==================== PAGE 3: IMPLEMENTATION ROADMAP ====================
    if 'roadmap' in results and results.get('roadmap'):
        elements.append(PageBreak())  # New page for roadmap

        elements.append(Paragraph("Implementation Roadmap", section_style))
        elements.append(Paragraph("<i>A phased approach to advance your AI maturity</i>",
                                 ParagraphStyle('italic', parent=body_style, fontSize=9, textColor=colors.HexColor('#666666'))))
        elements.append(Spacer(1, 0.3*inch))

        # Add detailed phase descriptions
        for phase in results['roadmap']:
            phase_name = phase.get('name', '')
            timeframe = phase.get('timeframe', '')
            initiatives = phase.get('initiatives', [])

            # Phase header
            phase_header = Paragraph(f"<b>{phase_name}</b> ({timeframe})",
                                    ParagraphStyle('phase_header',
                                                  parent=styles['Heading3'],
                                                  fontSize=12,
                                                  textColor=navy_blue,
                                                  spaceAfter=8))
            elements.append(phase_header)

            # Initiatives
            for initiative in initiatives:
                bullet = Paragraph(f"• {initiative}", bullet_style)
                elements.append(bullet)

            elements.append(Spacer(1, 0.15*inch))

    # ==================== FOOTER ====================
    elements.append(Spacer(1, 0.5*inch))

    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#999999'),
        alignment=TA_CENTER
    )

    footer_text = f"<i>Powered by DataBeat AI Maturity Assessment  •  {datetime.now().strftime('%Y')}</i>"
    elements.append(Paragraph(footer_text, footer_style))

    # Build PDF with page numbers
    doc.build(elements, onFirstPage=add_page_number, onLaterPages=add_page_number)

    # Get PDF bytes
    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes

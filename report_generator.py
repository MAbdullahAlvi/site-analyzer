from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle, HRFlowable, PageBreak, KeepTogether)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.graphics.shapes import Drawing, Rect, String, Circle
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics import renderPDF
import os
from datetime import datetime

# Color palette
PRIMARY = colors.HexColor('#1a1a2e')
ACCENT = colors.HexColor('#e94560')
SUCCESS = colors.HexColor('#0f9b58')
WARNING = colors.HexColor('#f39c12')
DANGER = colors.HexColor('#e74c3c')
INFO = colors.HexColor('#3498db')
LIGHT_BG = colors.HexColor('#f8f9fa')
BORDER = colors.HexColor('#dee2e6')
TEXT_DARK = colors.HexColor('#212529')
TEXT_MUTED = colors.HexColor('#6c757d')
WHITE = colors.white


def score_color(score):
    if score >= 80: return SUCCESS
    if score >= 60: return INFO
    if score >= 40: return WARNING
    return DANGER


def generate_pdf_report(report_data, job_id):
    output_path = f'/tmp/{job_id}_seo_report.pdf'
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm
    )

    styles = getSampleStyleSheet()
    story = []

    # Custom styles
    title_style = ParagraphStyle('CustomTitle', parent=styles['Title'],
        fontSize=28, textColor=WHITE, spaceAfter=6, fontName='Helvetica-Bold',
        alignment=TA_CENTER)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
        fontSize=12, textColor=colors.HexColor('#adb5bd'), spaceAfter=4,
        fontName='Helvetica', alignment=TA_CENTER)
    h1_style = ParagraphStyle('H1', parent=styles['Heading1'],
        fontSize=16, textColor=PRIMARY, spaceAfter=8, spaceBefore=12,
        fontName='Helvetica-Bold', borderPad=4)
    h2_style = ParagraphStyle('H2', parent=styles['Heading2'],
        fontSize=13, textColor=PRIMARY, spaceAfter=6, spaceBefore=8,
        fontName='Helvetica-Bold')
    body_style = ParagraphStyle('Body', parent=styles['Normal'],
        fontSize=9, textColor=TEXT_DARK, spaceAfter=4, fontName='Helvetica',
        leading=14)
    muted_style = ParagraphStyle('Muted', parent=styles['Normal'],
        fontSize=8, textColor=TEXT_MUTED, fontName='Helvetica')
    url_style = ParagraphStyle('URL', parent=styles['Normal'],
        fontSize=7.5, textColor=INFO, fontName='Helvetica')

    meta = report_data['meta']
    summary = report_data['summary']
    seo_health = report_data['seo_health']
    performance = report_data['performance']

    # ─── COVER PAGE ───────────────────────────────────────────────────────────
    # Dark header block
    header_data = [['', '', '']]
    header_table = Table(header_data, colWidths=[doc.width])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PRIMARY),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [PRIMARY]),
        ('TOPPADDING', (0, 0), (-1, -1), 40),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 40),
    ]))

    story.append(Spacer(1, 0.5 * cm))

    # Title in a colored box
    cover_box = Table([
        [Paragraph('SEO AUDIT REPORT', title_style)],
        [Paragraph(f'<b>{meta["base_url"]}</b>', subtitle_style)],
        [Paragraph(f'Generated: {meta["crawl_date"]}', muted_style)],
    ], colWidths=[doc.width])
    cover_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PRIMARY),
        ('TOPPADDING', (0, 0), (-1, -1), 20),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 20),
        ('LEFTPADDING', (0, 0), (-1, -1), 20),
        ('RIGHTPADDING', (0, 0), (-1, -1), 20),
        ('ROUNDEDCORNERS', (0, 0), (-1, -1), 8),
    ]))
    story.append(cover_box)
    story.append(Spacer(1, 0.5 * cm))

    # ─── OVERVIEW STATS ───────────────────────────────────────────────────────
    story.append(Paragraph('Overview', h1_style))
    story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
    story.append(Spacer(1, 0.3 * cm))

    avg_score = summary['avg_seo_score']
    stat_color = score_color(avg_score)

    stats_data = [
        [
            _stat_cell('Pages Crawled', str(summary['total_pages'])),
            _stat_cell('Working Pages', str(summary['working_pages']), SUCCESS),
            _stat_cell('Broken Pages', str(summary['broken_pages']), DANGER if summary['broken_pages'] > 0 else SUCCESS),
        ],
        [
            _stat_cell('Avg SEO Score', f"{avg_score}/100", stat_color),
            _stat_cell('Internal Links', str(summary['total_internal_links'])),
            _stat_cell('External Links', str(summary['total_external_links'])),
        ],
        [
            _stat_cell('Broken Ext. Links', str(summary['broken_external_links']), DANGER if summary['broken_external_links'] > 0 else SUCCESS),
            _stat_cell('Avg Load Time', f"{summary['avg_load_time']}s", WARNING if summary['avg_load_time'] > 2 else SUCCESS),
            _stat_cell('Pages w/ Schema', str(summary['pages_with_schema'])),
        ],
    ]

    stats_table = Table(stats_data, colWidths=[doc.width / 3] * 3, rowHeights=[2.5 * cm] * 3)
    stats_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_BG),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(stats_table)
    story.append(Spacer(1, 0.5 * cm))

    # ─── SEO HEALTH ───────────────────────────────────────────────────────────
    story.append(Paragraph('SEO Health Analysis', h1_style))
    story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
    story.append(Spacer(1, 0.3 * cm))

    dist = seo_health['score_distribution']
    health_data = [
        [Paragraph('<b>Score Range</b>', body_style), Paragraph('<b>Pages</b>', body_style), Paragraph('<b>Status</b>', body_style)],
        [Paragraph('Excellent (80–100)', body_style), Paragraph(str(dist['excellent']), body_style), _badge('EXCELLENT', SUCCESS)],
        [Paragraph('Good (60–79)', body_style), Paragraph(str(dist['good']), body_style), _badge('GOOD', INFO)],
        [Paragraph('Fair (40–59)', body_style), Paragraph(str(dist['fair']), body_style), _badge('FAIR', WARNING)],
        [Paragraph('Poor (0–39)', body_style), Paragraph(str(dist['poor']), body_style), _badge('POOR', DANGER)],
    ]
    health_table = Table(health_data, colWidths=[doc.width * 0.55, doc.width * 0.2, doc.width * 0.25])
    health_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(health_table)
    story.append(Spacer(1, 0.4 * cm))

    # SEO Missing elements
    story.append(Paragraph('Missing SEO Elements', h2_style))
    missing_data = [
        [Paragraph('<b>Element</b>', body_style), Paragraph('<b>Pages Affected</b>', body_style), Paragraph('<b>Impact</b>', body_style)],
        [Paragraph('Missing Title Tags', body_style), Paragraph(str(seo_health['pages_no_title']), body_style), _badge('HIGH', DANGER)],
        [Paragraph('Missing Meta Descriptions', body_style), Paragraph(str(seo_health['pages_no_meta']), body_style), _badge('HIGH', DANGER)],
        [Paragraph('Missing H1 Tags', body_style), Paragraph(str(seo_health['pages_no_h1']), body_style), _badge('MEDIUM', WARNING)],
        [Paragraph('Missing Canonical Tags', body_style), Paragraph(str(seo_health['pages_no_canonical']), body_style), _badge('MEDIUM', WARNING)],
    ]
    missing_table = Table(missing_data, colWidths=[doc.width * 0.55, doc.width * 0.2, doc.width * 0.25])
    missing_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#495057')),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(missing_table)

    # ─── TOP ISSUES ───────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph('Top SEO Issues', h2_style))

    if seo_health['top_issues']:
        issues_data = [[Paragraph('<b>Issue</b>', body_style), Paragraph('<b>Pages Affected</b>', body_style)]]
        for item in seo_health['top_issues']:
            issues_data.append([
                Paragraph(item['issue'], body_style),
                Paragraph(str(item['count']), body_style)
            ])
        issues_table = Table(issues_data, colWidths=[doc.width * 0.78, doc.width * 0.22])
        issues_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), ACCENT),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ]))
        story.append(issues_table)

    # ─── PAGE BREAKDOWN ───────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph('Page-by-Page Analysis', h1_style))
    story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
    story.append(Spacer(1, 0.3 * cm))

    pages = report_data.get('pages', [])
    if pages:
        page_rows = [[
            Paragraph('<b>URL</b>', muted_style),
            Paragraph('<b>Score</b>', muted_style),
            Paragraph('<b>Load</b>', muted_style),
            Paragraph('<b>Status</b>', muted_style),
            Paragraph('<b>Issues</b>', muted_style),
        ]]
        for page in pages[:50]:
            sc = page.get('seo_score', 0)
            lt = page.get('load_time', 0)
            url_short = page['url']
            if len(url_short) > 55:
                url_short = url_short[:52] + '...'

            page_rows.append([
                Paragraph(url_short, url_style),
                Paragraph(f'<font color="#{_hex(score_color(sc))}">{sc}</font>', body_style),
                Paragraph(f'{lt}s', body_style),
                Paragraph(str(page.get('status_code', 0)), body_style),
                Paragraph(str(len(page.get('issues', []))), body_style),
            ])

        col_widths = [doc.width * 0.50, doc.width * 0.1, doc.width * 0.1, doc.width * 0.1, doc.width * 0.1]
        pages_table = Table(page_rows, colWidths=col_widths, repeatRows=1)
        pages_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(pages_table)

    # ─── BROKEN PAGES ─────────────────────────────────────────────────────────
    broken = report_data.get('broken_pages', [])
    if broken:
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph('Broken Pages', h2_style))
        broken_rows = [[Paragraph('<b>URL</b>', muted_style), Paragraph('<b>Error</b>', muted_style)]]
        for page in broken:
            url_short = page['url']
            if len(url_short) > 65:
                url_short = url_short[:62] + '...'
            broken_rows.append([
                Paragraph(url_short, url_style),
                Paragraph(page.get('error', 'Unknown'), body_style)
            ])
        broken_table = Table(broken_rows, colWidths=[doc.width * 0.6, doc.width * 0.4])
        broken_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), DANGER),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fff5f5'), WHITE]),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(broken_table)

    # ─── BROKEN EXTERNAL LINKS ────────────────────────────────────────────────
    broken_ext = report_data.get('broken_external_links', [])
    if broken_ext:
        story.append(PageBreak())
        story.append(Paragraph('Broken External Links', h1_style))
        story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
        story.append(Spacer(1, 0.3 * cm))

        ext_rows = [[
            Paragraph('<b>URL</b>', muted_style),
            Paragraph('<b>Status</b>', muted_style),
            Paragraph('<b>Found On</b>', muted_style)
        ]]
        for link in broken_ext[:80]:
            url_short = link['url']
            if len(url_short) > 50: url_short = url_short[:47] + '...'
            src_short = link.get('source', '')
            if len(src_short) > 40: src_short = src_short[:37] + '...'
            ext_rows.append([
                Paragraph(url_short, url_style),
                Paragraph(str(link.get('status', 'N/A')), body_style),
                Paragraph(src_short, muted_style)
            ])

        ext_table = Table(ext_rows, colWidths=[doc.width * 0.48, doc.width * 0.12, doc.width * 0.4])
        ext_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), WARNING),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(ext_table)

    # ─── PERFORMANCE ──────────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph('Performance Analysis', h1_style))
    story.append(HRFlowable(width='100%', thickness=2, color=ACCENT))
    story.append(Spacer(1, 0.3 * cm))

    perf_data = [
        [Paragraph('<b>Metric</b>', body_style), Paragraph('<b>Value</b>', body_style), Paragraph('<b>Status</b>', body_style)],
        [Paragraph('Average Load Time', body_style), Paragraph(f"{performance['avg_load_time']}s", body_style),
         _badge('GOOD', SUCCESS) if performance['avg_load_time'] < 2 else _badge('SLOW', WARNING)],
        [Paragraph('Fast Pages (< 1s)', body_style), Paragraph(str(performance['fast_pages']), body_style), _badge('FAST', SUCCESS)],
        [Paragraph('Slow Pages (≥ 3s)', body_style), Paragraph(str(performance['slow_pages']), body_style),
         _badge('SLOW', DANGER) if performance['slow_pages'] > 0 else _badge('NONE', SUCCESS)],
    ]
    perf_table = Table(perf_data, colWidths=[doc.width * 0.55, doc.width * 0.2, doc.width * 0.25])
    perf_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(perf_table)

    if performance.get('slowest_pages'):
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph('Slowest Pages', h2_style))
        slow_rows = [[Paragraph('<b>URL</b>', muted_style), Paragraph('<b>Load Time</b>', muted_style)]]
        for page in performance['slowest_pages']:
            url_short = page['url']
            if len(url_short) > 70: url_short = url_short[:67] + '...'
            slow_rows.append([
                Paragraph(url_short, url_style),
                Paragraph(f"{page['load_time']}s", body_style)
            ])
        slow_table = Table(slow_rows, colWidths=[doc.width * 0.78, doc.width * 0.22])
        slow_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#495057')),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDER),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(slow_table)

    # ─── FOOTER ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 1 * cm))
    story.append(HRFlowable(width='100%', thickness=1, color=BORDER))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(
        f'SEO Crawler Report • {meta["base_url"]} • {meta["crawl_date"]}',
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=7,
                       textColor=TEXT_MUTED, alignment=TA_CENTER)
    ))

    doc.build(story)
    return output_path


def _stat_cell(label, value, color=PRIMARY):
    style = ParagraphStyle('StatVal', fontSize=20, fontName='Helvetica-Bold',
                           textColor=color, alignment=TA_CENTER)
    label_style = ParagraphStyle('StatLabel', fontSize=8, fontName='Helvetica',
                                 textColor=TEXT_MUTED, alignment=TA_CENTER, spaceAfter=2)
    return [Paragraph(label, label_style), Paragraph(value, style)]


def _badge(text, color):
    style = ParagraphStyle('Badge', fontSize=8, fontName='Helvetica-Bold',
                           textColor=WHITE, alignment=TA_CENTER, backColor=color,
                           borderPad=2)
    return Paragraph(f'  {text}  ', style)


def _hex(color):
    r = int(color.red * 255)
    g = int(color.green * 255)
    b = int(color.blue * 255)
    return f'{r:02x}{g:02x}{b:02x}'

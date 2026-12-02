from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, LongTable


def generate(data: dict, path: Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Cell',parent=styles['Normal'],fontSize=8,leading=10))
    doc=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=46,bottomMargin=42,
                          title='StudyFlow Preparation Report',author='Rahul Thakur')
    story=[Paragraph('StudyFlow',styles['Title']),Paragraph('Study preparation report',styles['Heading2']),
           Paragraph('Generated (UTC): '+datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M'),styles['Normal']),Spacer(1,16)]
    summary=[['Subjects','Total topics','Completed','Pending','Progress'],
             [data['total_subjects'],data['total_topics'],data['completed_topics'],data['pending_topics'],f"{data['progress_percent']:g}%"]]
    def style(table):
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#19394B')),
            ('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
            ('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F1F5F9'),colors.white]),
            ('BOTTOMPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),8),('FONTSIZE',(0,0),(-1,-1),9)]))
        return table
    story += [style(Table(summary,colWidths=[102]*5)),Spacer(1,20),Paragraph('Subject-wise preparation',styles['Heading2'])]
    rows=[['Subject','Exam date','Total','Done','Pending','Progress']]
    for s in data['subjects']:
        rows.append([Paragraph(escape(s['name']),styles['Cell']),s['exam_date'],s['total_topics'],s['completed_topics'],s['pending_topics'],f"{s['progress_percent']:g}%"])
    story.append(style(LongTable(rows,colWidths=[175,85,53,53,70,74],repeatRows=1)))
    if not data['subjects']: story.append(Paragraph('No subjects added yet.',styles['Normal']))
    story += [Spacer(1,12),Paragraph('Progress = completed topics divided by total topics. Subjects without topics have 0% progress.',styles['Normal'])]
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8); canvas.setFillColor(colors.HexColor('#475569'))
        canvas.drawString(42,24,'StudyFlow | Preparation report'); canvas.drawRightString(A4[0]-42,24,f'Page {doc.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

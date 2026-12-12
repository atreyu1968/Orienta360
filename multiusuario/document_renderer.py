"""Maquetación A4 compartida; exclusivamente documentos sintéticos no oficiales."""
from io import BytesIO

WARNING="DEMOSTRACIÓN · MODELO INTERNO NO OFICIAL · DATOS FICTICIOS"
FOOTER="Orienta360 | DEMOSTRACIÓN · NO OFICIAL"
BLUE="24496C"
GRAY="475569"

def render_document(title,document_sections,fmt,logos=None):
    logos=logos or {}
    out=BytesIO()
    if fmt=="pdf":
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.colors import HexColor
        from reportlab.lib.enums import TA_CENTER
        from xml.sax.saxutils import escape
        navy=HexColor("#"+BLUE)
        gray=HexColor("#"+GRAY)
        title_style=ParagraphStyle("Title",fontName="Helvetica-Bold",fontSize=19,leading=24,textColor=navy,spaceAfter=18)
        heading=ParagraphStyle("Section",fontName="Helvetica-Bold",fontSize=11,leading=15,textColor=navy,spaceBefore=10,spaceAfter=4,keepWithNext=True)
        body=ParagraphStyle("Body",fontName="Helvetica",fontSize=10.5,leading=15,textColor=HexColor("#172033"),spaceAfter=5,allowWidows=0,allowOrphans=0)
        warning=ParagraphStyle("Warning",fontName="Helvetica-Bold",fontSize=9,leading=12,textColor=gray,alignment=TA_CENTER,spaceAfter=10)
        story=[Paragraph(escape(WARNING),warning),Paragraph(escape(title),title_style)]
        for key,value in document_sections:
            story.extend([Paragraph(escape(key),heading),Paragraph(escape(value).replace("\n","<br/>"),body),Spacer(1,3)])
        def furniture(canvas,doc):
            canvas.saveState()
            w,h=A4
            canvas.setStrokeColor(navy)
            canvas.setLineWidth(0.7)
            header_y=h-76 if logos else h-44
            canvas.line(48,header_y,w-48,header_y)
            canvas.setFillColor(navy)
            canvas.setFont("Helvetica-Bold",10)
            canvas.drawString(48,header_y+9,"Orienta360 · Departamento de Orientación")
            if logos:
                from reportlab.lib.utils import ImageReader
                for slot,x in (("gobierno",48),("centro",w-48-108)):
                    if slot in logos:
                        canvas.drawImage(ImageReader(BytesIO(logos[slot])),x,h-59,width=108,height=36)
            canvas.setFillColor(gray)
            canvas.setFont("Helvetica",8)
            canvas.drawString(48,28,FOOTER)
            canvas.drawRightString(w-48,28,f"Página {doc.page}")
            canvas.restoreState()
        SimpleDocTemplate(out,pagesize=A4,leftMargin=48,rightMargin=48,topMargin=92 if logos else 60,bottomMargin=48,
            title="Orienta360 - Demostración",author="Orienta360").build(story,onFirstPage=furniture,onLaterPages=furniture)
    elif fmt=="docx":
        from docx import Document
        from docx.shared import Cm,Pt,RGBColor
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        doc=Document()
        doc.core_properties.author="Orienta360"
        doc.core_properties.title="Orienta360 - Demostración"
        section=doc.sections[0]
        section.page_width=Cm(21)
        section.page_height=Cm(29.7)
        section.top_margin=Cm(3.3 if logos else 2.2)
        section.bottom_margin=Cm(2)
        section.left_margin=section.right_margin=Cm(1.7)
        section.header_distance=Cm(0.9)
        section.footer_distance=Cm(0.9)
        for style_name,size,color in (("Normal",11,"172033"),("Title",19,BLUE),("Heading 1",12,BLUE)):
            style=doc.styles[style_name]
            style.font.name="Arial"
            style.font.size=Pt(size)
            style.font.color.rgb=RGBColor.from_string(color)
            style.paragraph_format.space_after=Pt(5)
            if style_name=="Heading 1":
                style.paragraph_format.space_before=Pt(10)
                style.paragraph_format.keep_with_next=True
        header=section.header.paragraphs[0]
        if logos:
            from docx.enum.text import WD_TAB_ALIGNMENT
            header.paragraph_format.tab_stops.add_tab_stop(Cm(17.6),WD_TAB_ALIGNMENT.RIGHT)
            if "gobierno" in logos:
                header.add_run().add_picture(BytesIO(logos["gobierno"]),width=Cm(3.8))
            header.add_run("\t")
            if "centro" in logos:
                header.add_run().add_picture(BytesIO(logos["centro"]),width=Cm(3.8))
            header=section.header.add_paragraph()
        header.text="Orienta360 · Departamento de Orientación"
        header.runs[0].font.color.rgb=RGBColor.from_string(BLUE)
        w=doc.add_paragraph(WARNING)
        w.alignment=WD_ALIGN_PARAGRAPH.CENTER
        w.runs[0].bold=True
        w.runs[0].font.size=Pt(9)
        doc.add_heading(title,0)
        for key,value in document_sections:
            doc.add_heading(key,level=1)
            doc.add_paragraph(value)
        footer=section.footer.paragraphs[0]
        footer.text=FOOTER+" · Página "
        field=OxmlElement("w:fldSimple")
        field.set(qn("w:instr"),"PAGE")
        footer._p.append(field)
        doc.save(out)
    elif fmt=="odt":
        from odt_export import make_odt
        return make_odt(title,WARNING,document_sections,logos)
    else:
        raise ValueError("Formato no disponible.")
    return out.getvalue()

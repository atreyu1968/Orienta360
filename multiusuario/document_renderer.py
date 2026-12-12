# Motor reutilizado de informes.py (62804cf7f83f20752923695e3f1308b6d659d8ad).
def render_document(title,document_sections,fmt):
    from io import BytesIO
    out=BytesIO()
    warning="DEMOSTRACIÓN · MODELO INTERNO NO OFICIAL · DATOS FICTICIOS"
    if fmt=="pdf":
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.pagesizes import A4
        from xml.sax.saxutils import escape
        styles=getSampleStyleSheet()
        story=[Paragraph(escape(warning),styles["Heading3"]),Paragraph(escape(title),styles["Title"])]
        for key,value in document_sections:
            story.extend([Paragraph(escape(key),styles["Heading2"]),Paragraph(escape(value).replace("\n","<br/>"),styles["BodyText"]),Spacer(1,8)])
        def footer(canvas,doc):
            canvas.saveState()
            canvas.setFont("Helvetica",8)
            canvas.drawString(42,25,"Orienta360 | DEMOSTRACIÓN · NO OFICIAL")
            canvas.drawRightString(A4[0]-42,25,str(doc.page))
            canvas.restoreState()
        SimpleDocTemplate(out,pagesize=A4,title="Orienta360 - Demostración",author="Orienta360").build(story,onFirstPage=footer,onLaterPages=footer)
    elif fmt=="docx":
        from docx import Document
        doc=Document()
        doc.core_properties.author="Orienta360"
        doc.sections[0].header.paragraphs[0].text=warning
        doc.add_heading(title,0)
        for key,value in document_sections:
            doc.add_heading(key,level=1)
            doc.add_paragraph(value)
        doc.sections[0].footer.paragraphs[0].text="Orienta360 | DEMOSTRACIÓN · NO OFICIAL"
        doc.save(out)
    elif fmt=="odt":
        from odt_export import make_odt
        return make_odt(title,warning,document_sections)
    else:
        raise ValueError("Formato no disponible.")
    return out.getvalue()


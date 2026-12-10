"""Generador de informes INTERNOS, no oficiales, exclusivamente de demostración."""
import json
from datetime import date
from expediente import clean, iso
from solicitudes import active_enrolment

TABLES=("informes_demo",)
TEMPLATES={
 "ORI-04":("Entrevista con el alumnado",("Motivo y objetivo","Información relevante","Acuerdos","Seguimiento")),
 "ORI-05":("Entrevista familiar",("Motivo","Información educativa relevante","Acuerdos","Seguimiento")),
 "ORI-13":("Plan individual de intervención",("Necesidades observadas","Objetivos","Actuaciones y responsables","Indicadores y revisión")),
 "ORI-14":("Informe de seguimiento",("Objetivos previos","Actuaciones realizadas","Evolución observada","Propuestas y revisión")),
 "ORI-15":("Informe de cierre",("Motivo inicial","Actuaciones realizadas","Resultados","Recomendaciones posteriores")),
 "ORI-16":("Asesoramiento al profesorado",("Consulta","Orientaciones metodológicas","Medidas propuestas","Seguimiento")),
 "FP-02":("Adaptación de las condiciones de evaluación",("Barreras observadas","Medidas de accesibilidad y evaluación","Responsables","Comprobación de resultados de aprendizaje")),
 "FP-03":("Apoyo durante la FEOE",("Necesidades funcionales","Medidas de apoyo y accesibilidad","Coordinación y responsables","Seguimiento")),
}
def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS informes_demo (
       id INTEGER PRIMARY KEY,
       alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
       curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
       matricula_id INTEGER NOT NULL,
       fecha TEXT NOT NULL, codigo TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1,
       estado TEXT NOT NULL CHECK(estado IN ('borrador','revisado')),
       contenido TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
       FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id)
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS informes_alumno ON informes_demo(alumno_id,curso_id,fecha)")
def fields(code):
    if code not in TEMPLATES:
        raise ValueError("Modelo oficial o no implementado: no se permite generar un sustituto.")
    return TEMPLATES[code][1]
def normalise(code,values):
    keys=fields(code)
    if set(values)!=set(keys):
        raise ValueError("Campos incompatibles con la plantilla.")
    return {k:clean(values[k],4000) for k in keys}
def new_report(db,aid,course,day,code,values):
    values=normalise(code,values)
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        row=db.execute("""SELECT a.cial,a.nombre,a.apellidos,c.inicio||'-'||c.fin,e.nombre,g.nivel,g.nombre,g.turno
          FROM matriculas m JOIN alumnado a ON a.id=m.alumno_id JOIN cursos_academicos c ON c.id=m.curso_id
          JOIN grupos g ON g.id=m.grupo_id JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.id=?""",(mid,)).fetchone()
        payload=dict(zip(("cial","nombre","apellidos","curso","ensenanza","nivel","grupo","turno"),row))
        payload.update(titulo=TEMPLATES[code][0],campos=values)
        return db.execute("""INSERT INTO informes_demo(alumno_id,curso_id,matricula_id,fecha,codigo,estado,contenido)
           VALUES (?,?,?,?,?,'borrador',?)""",(aid,course,mid,day,code,json.dumps(payload,ensure_ascii=False))).lastrowid
def listing(db,aid):
    return db.execute("SELECT id,fecha,codigo,estado,revision FROM informes_demo WHERE alumno_id=? ORDER BY fecha DESC,id DESC",(aid,)).fetchall()
def get(db,aid,rid):
    row=db.execute("SELECT fecha,codigo,estado,contenido,revision,version,curso_id FROM informes_demo WHERE id=? AND alumno_id=?",(rid,aid)).fetchone()
    if not row:
        raise ValueError("Informe inexistente.")
    return dict(fecha=row[0],codigo=row[1],estado=row[2],contenido=json.loads(row[3]),revision=row[4],version=row[5],curso_id=row[6],id=rid)
def update(db,aid,rid,revision,values,review=False):
    with db:
        db.execute("BEGIN IMMEDIATE")
        report=get(db,aid,rid)
        state=db.execute("SELECT estado FROM cursos_academicos WHERE id=?",(report["curso_id"],)).fetchone()[0]
        if state!="activo" or report["estado"]!="borrador" or report["revision"]!=revision:
            raise ValueError("El informe no es editable o ha cambiado.")
        values=normalise(report["codigo"],values)
        if review and not all(values.values()):
            raise ValueError("Complete todos los campos antes de revisar.")
        report["contenido"]["campos"]=values
        db.execute("UPDATE informes_demo SET contenido=?,revision=revision+1,estado=? WHERE id=?",
          (json.dumps(report["contenido"],ensure_ascii=False),"revisado" if review else "borrador",rid))
def sections(report):
    p=report["contenido"]
    return [
      ("Identificación",f"{p['apellidos']}, {p['nombre']} | CIAL: {p['cial']}"),
      ("Matrícula",f"{p['curso']} | {p['nivel']}.º {p['ensenanza']} | Grupo {p['grupo']} | {p['turno']}"),
      ("Registro",f"{report['codigo']} · modelo interno v{report['version']} · informe {report['id']} · {report['fecha']} · {report['estado']}"),
      *p["campos"].items()]
def preview_text(report):
    return "DEMOSTRACIÓN — NO OFICIAL\n"+report["contenido"]["titulo"]+"\n\n"+"\n\n".join(k+"\n"+v for k,v in sections(report))
def render(report,fmt):
    """Genera en memoria; no escribe archivos temporales. Solo informes revisados."""
    if report["estado"]!="revisado":
        raise ValueError("Revise el informe antes de exportar.")
    from io import BytesIO
    out=BytesIO()
    title=report["contenido"]["titulo"]
    warning="DEMOSTRACIÓN · MODELO INTERNO NO OFICIAL · DATOS FICTICIOS"
    if fmt=="pdf":
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.pagesizes import A4
        from xml.sax.saxutils import escape
        styles=getSampleStyleSheet()
        story=[Paragraph(escape(warning),styles["Heading3"]),Paragraph(escape(title),styles["Title"])]
        for key,value in sections(report):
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
        for key,value in sections(report):
            doc.add_heading(key,level=1)
            doc.add_paragraph(value)
        doc.sections[0].footer.paragraphs[0].text="Orienta360 | DEMOSTRACIÓN · NO OFICIAL"
        doc.save(out)
    elif fmt=="odt":
        from odt_export import make_odt
        return make_odt(title,warning,sections(report))
    else:
        raise ValueError("Formato no disponible.")
    return out.getvalue()

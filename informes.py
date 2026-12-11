"""Generador de informes INTERNOS, no oficiales, exclusivamente de demostración."""
import json
from datetime import date
from expediente import clean, iso
from solicitudes import active_enrolment
from configuracion import centre,profile
import formularios_aux as aux
import psicopedagogia_aux as psi
import orientacion_aux as ori
import vocacion as voc
from trazabilidad import individual_meta,assert_current,history
import referente_ix_guardado as ix

TABLES=("informes_demo",)
TEMPLATES={
 voc.CODE:("Informe individual de orientación vocacional",voc.FIELDS),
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
    if code in aux.MODELS:
        return aux.MODELS[code][1]
    if code not in TEMPLATES:
        raise ValueError("Modelo oficial o no implementado: no se permite generar un sustituto.")
    return TEMPLATES[code][1]
def normalise(code,values):
    keys=fields(code)
    if set(values)!=set(keys):
        raise ValueError("Campos incompatibles con la plantilla.")
    values={k:clean(values[k],4000) for k in keys}
    if code in aux.MODELS:
        aux.validate(code,values)
    return values
def new_report(db,aid,course,day,code,values,source_action=None,competency_id=None,previous_id=None,reuse_references=False,guidance_id=None):
    values=normalise(code,values)
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        row=db.execute("""SELECT a.cial,a.nombre,a.apellidos,c.inicio||'-'||c.fin,e.nombre,g.nivel,g.nombre,g.turno
          FROM matriculas m JOIN alumnado a ON a.id=m.alumno_id JOIN cursos_academicos c ON c.id=m.curso_id
          JOIN grupos g ON g.id=m.grupo_id JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.id=?""",(mid,)).fetchone()
        payload=dict(zip(("cial","nombre","apellidos","curso","ensenanza","nivel","grupo","turno"),row))
        payload.update(titulo=(aux.MODELS if code in aux.MODELS else TEMPLATES)[code][0],campos=values)
        if reuse_references and code not in ori.REFS:
            raise ValueError("Reutilización de referentes no aplicable.")
        if code in ori.MODELS:
            if source_action is not None:
                raise ValueError("Origen de actuación no aplicable.")
            prefill,provenance=ori.context(db,aid,course,mid,day,code,competency_id,previous_id,reuse_references)
            values.update(prefill)
            payload.update(provenance,fuente_auxiliar=ori.metadata(code))
            if code in ori.CO:
                payload["nacimiento"]=profile(db,aid)[2]
        elif code in psi.MODELS:
            if source_action is not None or competency_id is not None:
                raise ValueError("Origen no aplicable a esta guía.")
            previous=psi.context(db,aid,course,mid,day,code,previous_id)
            payload["fuente_auxiliar"]=psi.metadata(code)
            if previous:
                payload["informe_previo"]=previous
        elif previous_id is not None:
            raise ValueError("Informe anterior no aplicable.")
        elif code in aux.MODELS:
            if source_action is not None:
                raise ValueError("Origen de actuación no aplicable.")
            prefill,origin=aux.context(db,aid,course,mid,day,code,competency_id)
            values.update(prefill)
            payload["fuente_auxiliar"]=aux.metadata(code)
            if origin:
                payload["valoracion_origen"]=origin
        elif competency_id is not None:
            raise ValueError("Valoración no aplicable.")
        payload["centro"]=dict(zip(("denominacion","codigo","municipio","eoep","profesional"),centre(db)))
        if guidance_id is not None:
            if code!=voc.CODE or source_action is not None:
                raise ValueError("Plan vocacional no aplicable.")
            values,origin=voc.report_fields(db,aid,course,day,guidance_id)
            payload.update(campos=values,plan_vocacional=origin)
        if source_action is not None:
            values,origin=action_fields(db,aid,course,day,code,source_action)
            payload.update(campos=values,origen_actuacion=origin)
        return db.execute("""INSERT INTO informes_demo(alumno_id,curso_id,matricula_id,fecha,codigo,estado,contenido)
           VALUES (?,?,?,?,?,'borrador',?)""",(aid,course,mid,day,code,json.dumps(payload,ensure_ascii=False))).lastrowid
def listing(db,aid):
    return db.execute("SELECT id,fecha,codigo,estado,revision FROM informes_demo WHERE alumno_id=? ORDER BY fecha DESC,id DESC",(aid,)).fetchall()
def get(db,aid,rid):
    row=db.execute("SELECT fecha,codigo,estado,contenido,revision,version,curso_id FROM informes_demo WHERE id=? AND alumno_id=?",(rid,aid)).fetchone()
    if not row:
        raise ValueError("Informe inexistente.")
    return dict(fecha=row[0],codigo=row[1],estado=row[2],contenido=json.loads(row[3]),revision=row[4],version=row[5],curso_id=row[6],id=rid)
def update(db,aid,rid,revision,values,review=False,narrative=None,matrix=None):
    with db:
        db.execute("BEGIN IMMEDIATE")
        report=get(db,aid,rid)
        state=db.execute("SELECT estado FROM cursos_academicos WHERE id=?",(report["curso_id"],)).fetchone()[0]
        if state!="activo" or report["estado"]!="borrador" or report["revision"]!=revision:
            raise ValueError("El informe no es editable o ha cambiado.")
        values=normalise(report["codigo"],values)
        if report["codigo"] in aux.MODELS:
            aux.validate(report["codigo"],values,review)
        elif review and not all(values.values()):
            raise ValueError("Complete todos los campos antes de revisar.")
        p=report["contenido"]
        if matrix is not None or "matriz_ix" in p:
            if report["codigo"] not in ix.VARIANTS:raise ValueError("Matriz no aplicable.")
            previous=p.get("matriz_ix")
            if previous is not None:ix.validate_stored(report["codigo"],p["campos"],previous)
            updated=ix.pack(report["codigo"],values,matrix if matrix is not None else previous["materias"])
            delta=ix.change(previous,updated,revision+1)
            if delta is not None:p["historial_matriz_ix"]=(p.get("historial_matriz_ix",[])+[delta])[-100:]
            p["matriz_ix"]=updated
        provenance=individual_meta(db,aid,report,values,narrative)
        if review: assert_current(db,aid,report,values,provenance)
        report["contenido"]["historial_redaccion"]=history(report["contenido"],values,provenance,revision,review)
        report["contenido"]["campos"]=values
        if provenance: report["contenido"]["redaccion_local"]=provenance
        else: report["contenido"].pop("redaccion_local",None)
        db.execute("UPDATE informes_demo SET contenido=?,revision=revision+1,estado=? WHERE id=?",
          (json.dumps(report["contenido"],ensure_ascii=False),"revisado" if review else "borrador",rid))
def sections(report):
    p=report["contenido"]
    return [
      *(([("Centro", p["centro"]["denominacion"]+" | "+p["centro"]["codigo"]),("Profesional de referencia (sin firma)",p["centro"]["profesional"])]) if "centro" in p else []),
      ("Identificación",f"{p['apellidos']}, {p['nombre']} | CIAL: {p['cial']}"),
      *(([("Fecha de nacimiento",p["nacimiento"] or "No consta; comprobar antes de trasladar al original")]) if "nacimiento" in p else []),
      ("Matrícula",f"{p['curso']} | {p['nivel']}.º {p['ensenanza']} | Grupo {p['grupo']} | {p['turno']}"),
      ("Registro",f"{report['codigo']} · modelo interno v{report['version']} · informe {report['id']} · {report['fecha']} · {report['estado']}"),
      *(([("Actuación de origen",str(p["origen_actuacion"]))]) if "origen_actuacion" in p else []),
      *(([("Fuente del modelo",p["fuente_auxiliar"]["anexo"]+" | "+p["fuente_auxiliar"]["curso_fuente"]+" | "+p["fuente_auxiliar"]["url"]),("Advertencia","Ficha preparatoria ficticia. No sustituye el original, no acredita consentimiento, acuerdo, idoneidad ni firma. Verificar y tramitar el documento oficial por el procedimiento del centro.")]) if "fuente_auxiliar" in p else []),
      *(([("Valoración de origen",str(p["valoracion_origen"]["id"])+" | "+p["valoracion_origen"]["fecha"])]) if "valoracion_origen" in p else []),
      *(([("Informe previo de demostración",f"Registro {p['informe_previo']['id']} · {p['informe_previo']['fecha']} · revisión {p['informe_previo']['revision']} · informe inicial {p['informe_previo']['inicial_id']}")]) if "informe_previo" in p else []),
      *(([("Aviso psicopedagógico","Documento ficticio de trabajo. No identifica necesidades oficialmente, no emite dictamen, no autoriza escolarización ni sustituye la evaluación, las firmas o los visados exigibles.")]) if report["codigo"] in psi.MODELS else []),
      *(([("Informe comunicado de ejemplo",f"Registro {p['acta_informe']['id']} · {p['acta_informe']['fecha']} · revisión {p['acta_informe']['revision']}")]) if "acta_informe" in p else []),
      *(([("Referentes de origen",", ".join(map(str,p["referentes_origen"])))]) if "referentes_origen" in p else []),
      *(([("Plan vocacional de origen",f"Registro {p['plan_vocacional']['id']} · fecha de corte {p['plan_vocacional']['fecha_corte']}")]) if "plan_vocacional" in p else []),
      *p["campos"].items(),
      *([("Matriz IX — selecciones manuales",ix.summary(report["codigo"],p["campos"],p["matriz_ix"]))] if "matriz_ix" in p else [])]
def preview_text(report):
    return "DEMOSTRACIÓN — NO OFICIAL\n"+report["contenido"]["titulo"]+"\n\n"+"\n\n".join(k+"\n"+v for k,v in sections(report))
def render(report,fmt):
    """Genera en memoria; no escribe archivos temporales. Solo informes revisados."""
    if report["estado"]!="revisado":
        raise ValueError("Revise el informe antes de exportar.")
    return render_document(report["contenido"]["titulo"],sections(report),fmt)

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

ACTION_MODELS={"Entrevista alumnado":"ORI-04","Entrevista familia":"ORI-05","Asesoramiento docente":"ORI-16"}
def action_fields(db,aid,course,day,code,iid):
    row=db.execute("""SELECT i.fecha,i.categoria,i.estado,d.objetivo,d.resumen,d.acuerdos,d.revision
        FROM intervenciones i JOIN actuaciones_detalle d ON d.intervencion_id=i.id
        WHERE i.id=? AND i.alumno_id=? AND i.curso_id=?""",(iid,aid,course)).fetchone()
    if not row or row[0]>day:
        raise ValueError("Actuación de origen incompatible.")
    when,kind,state,goal,summary,agreements,review=row
    if ACTION_MODELS.get(kind)!=code:
        raise ValueError("Modelo incompatible con la actuación.")
    values=dict(zip(fields(code),(goal,summary,agreements,("Revisión prevista: "+review) if review else "")))
    return normalise(code,values),iid

def action_sources(db,aid,course):
    rows=db.execute("""SELECT i.id,i.fecha,i.categoria FROM intervenciones i
       JOIN actuaciones_detalle d ON d.intervencion_id=i.id
       WHERE i.alumno_id=? AND i.curso_id=? ORDER BY i.fecha DESC,i.id DESC""",(aid,course)).fetchall()
    return [(iid,day,kind,ACTION_MODELS[kind]) for iid,day,kind in rows if kind in ACTION_MODELS]

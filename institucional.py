"""Planificación y memoria institucional. Exclusivamente datos sintéticos."""
import json
from datetime import date
from expediente import iso,clean
from configuracion import centre
from trazabilidad import institutional_meta,history
TABLES=("institucional_demo",)
MODELS={
 "plan":("Plan anual de trabajo",("Contexto y necesidades","Objetivos","Acción tutorial","Orientación académica y profesional","Atención a la diversidad","Coordinación y recursos","Temporalización e indicadores")),
 "trimestral":("Informe periódico de orientación",("Actuaciones y valoración","Cumplimiento de objetivos","Dificultades","Propuestas para el siguiente periodo")),
 "memoria":("Memoria final de orientación",("Evaluación del plan anual","Acción tutorial","Orientación académica y profesional","Atención a la diversidad","Coordinación","Resultados y dificultades","Propuestas de mejora"))
}
def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS institucional_demo (
      id INTEGER PRIMARY KEY, curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
      tipo TEXT NOT NULL CHECK(tipo IN ('plan','trimestral','memoria')),
      desde TEXT NOT NULL,hasta TEXT NOT NULL,estado TEXT NOT NULL CHECK(estado IN ('borrador','revisado')),
      revision INTEGER NOT NULL DEFAULT 1,contenido TEXT NOT NULL)""")
def period(db,course,start,end):
    iso(start);iso(end)
    row=db.execute("SELECT inicio,fin,estado FROM cursos_academicos WHERE id=?",(course,)).fetchone()
    if not row or not f"{row[0]}-09-01"<=start<=end<=f"{row[1]}-08-31":
        raise ValueError("Periodo incompatible con el curso académico.")
    return row
def statistics(db,course,start,end):
    period(db,course,start,end)
    args=(course,start,end)
    def count(sql):
        return db.execute(sql,args).fetchone()[0]
    def grouped(sql):
        return dict(db.execute(sql,args).fetchall())
    metrics={
      "Alumnado matriculado en algún momento del periodo":count("""SELECT count(DISTINCT alumno_id) FROM matriculas
        WHERE curso_id=? AND (fecha_baja IS NULL OR fecha_baja>=?) AND fecha_alta<=?"""),
      "Alumnado con intervención registrada":count("SELECT count(DISTINCT alumno_id) FROM intervenciones WHERE curso_id=? AND fecha BETWEEN ? AND ?"),
      "Intervenciones registradas":count("SELECT count(*) FROM intervenciones WHERE curso_id=? AND fecha BETWEEN ? AND ?"),
      "Seguimientos de intervenciones":count("""SELECT count(*) FROM seguimientos s JOIN intervenciones i ON i.id=s.intervencion_id
        WHERE i.curso_id=? AND s.fecha BETWEEN ? AND ?"""),
      "Solicitudes recibidas":count("SELECT count(*) FROM solicitudes WHERE curso_id=? AND fecha BETWEEN ? AND ?"),
      "Informes creados":count("SELECT count(*) FROM informes_demo WHERE curso_id=? AND fecha BETWEEN ? AND ?"),
      "Medidas propuestas":count("SELECT count(*) FROM medidas_demo WHERE curso_id=? AND fecha BETWEEN ? AND ?"),
      "Revisiones de medidas (sin alta inicial)":count("""SELECT count(*) FROM medidas_revision_demo r JOIN medidas_demo m ON m.id=r.medida_id
         WHERE m.curso_id=? AND r.fecha BETWEEN ? AND ? AND r.estado!='propuesta'"""),
      "Citas/tareas por fecha programada":count("SELECT count(*) FROM agenda_demo WHERE curso_id=? AND fecha BETWEEN ? AND ?")
    }
    # No difundir recuentos pequeños de seguimiento individual; no garantiza anonimato.
    for label,sql in (
        ("Alumnado con nuevo seguimiento de asistencia o continuidad","SELECT count(DISTINCT alumno_id) FROM asistencia_casos_demo WHERE curso_id=? AND fecha BETWEEN ? AND ?"),
        ("Actuaciones de asistencia y continuidad","SELECT count(*) FROM asistencia_eventos_demo e JOIN asistencia_casos_demo c ON c.id=e.caso_id WHERE c.curso_id=? AND e.fecha BETWEEN ? AND ?")):
        n=count(sql)
        metrics[label]=n if n>=5 or n==0 else "1–4 (recuento restringido)"
    metrics["Actividades tutoriales previstas para el periodo"]=count("SELECT count(*) FROM tutoria_demo WHERE curso_id=? AND fecha BETWEEN ? AND ?")
    metrics["Actividades tutoriales realizadas"]=count("""SELECT count(*) FROM tutoria_eventos_demo e JOIN tutoria_demo t ON t.id=e.actividad_id
        WHERE t.curso_id=? AND e.fecha BETWEEN ? AND ? AND e.evento='realizada'""")
    metrics["Participaciones registradas en actividades tutoriales"]=count("""SELECT COALESCE(sum(e.asistentes),0) FROM tutoria_eventos_demo e JOIN tutoria_demo t ON t.id=e.actividad_id
        WHERE t.curso_id=? AND e.fecha BETWEEN ? AND ? AND e.evento='realizada'""")
    metrics["Coordinaciones institucionales"]=count("SELECT count(*) FROM coordinacion_demo WHERE curso_id=? AND fecha BETWEEN ? AND ? AND alumno_id IS NULL")
    n=count("SELECT count(*) FROM coordinacion_demo WHERE curso_id=? AND fecha BETWEEN ? AND ? AND alumno_id IS NOT NULL")
    metrics["Coordinaciones individuales"]=n if n>=5 or n==0 else "1–4 (recuento restringido)"
    by_stage=grouped("""SELECT e.etapa,count(DISTINCT m.alumno_id) FROM matriculas m JOIN grupos g ON g.id=m.grupo_id
      JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.curso_id=? AND (m.fecha_baja IS NULL OR m.fecha_baja>=?) AND m.fecha_alta<=? GROUP BY e.etapa ORDER BY e.etapa""")
    # Solo agregados generales; no texto libre ni categorías clínicas ni grupos reducidos.
    return {"totales":metrics,"matriculas_por_etapa":by_stage}
def keys(kind):
    if kind not in MODELS:
        raise ValueError("Modelo institucional desconocido.")
    return MODELS[kind][1]
def create_document(db,course,kind,start,end):
    row=period(db,course,start,end)
    if kind=="plan" and (start,end)!=(f"{row[0]}-09-01",f"{row[1]}-08-31"):
        raise ValueError("El plan abarca el curso académico completo.")
    if kind=="memoria" and (start,end)!=(f"{row[0]}-09-01",f"{row[1]}-08-31"):
        raise ValueError("La memoria abarca el curso académico completo.")
    fields={k:"" for k in keys(kind)}
    with db:
        db.execute("BEGIN IMMEDIATE")
        name,code,*_=centre(db)
        payload=dict(centro=name,codigo=code,curso=f"{row[0]}-{row[1]}",campos=fields,
                     estadisticas={} if kind=="plan" else statistics(db,course,start,end),
                     fecha_captura=date.today().isoformat())
        return db.execute("""INSERT INTO institucional_demo(curso_id,tipo,desde,hasta,estado,contenido)
          VALUES (?,?,?,?,'borrador',?)""",(course,kind,start,end,json.dumps(payload,ensure_ascii=False))).lastrowid
def listing(db,course):
    return db.execute("SELECT id,tipo,desde,hasta,estado,revision FROM institucional_demo WHERE curso_id=? ORDER BY id DESC",(course,)).fetchall()
def get(db,course,docid):
    row=db.execute("SELECT tipo,desde,hasta,estado,revision,contenido FROM institucional_demo WHERE id=? AND curso_id=?",(docid,course)).fetchone()
    if not row:
        raise ValueError("Documento inexistente en este curso.")
    return dict(id=docid,tipo=row[0],desde=row[1],hasta=row[2],estado=row[3],revision=row[4],contenido=json.loads(row[5]))
def save(db,course,docid,revision,values,review=False,refresh_stats=False,narrative=None):
    with db:
        db.execute("BEGIN IMMEDIATE")
        d=get(db,course,docid)
        if d["estado"]!="borrador" or d["revision"]!=revision:
            raise ValueError("Documento revisado o modificado en otra ventana.")
        if set(values)!=set(keys(d["tipo"])):
            raise ValueError("Campos incompatibles.")
        vals={k:clean(v,5000) for k,v in values.items()}
        if review and not all(vals.values()):
            raise ValueError("Complete todos los apartados antes de revisar.")
        p=d["contenido"]
        provenance=institutional_meta(p,vals,narrative)
        p["historial_redaccion"]=history(p,vals,provenance,revision,review)
        if provenance:p["redaccion_local"]=provenance
        else:p.pop("redaccion_local",None)
        p["campos"]=vals
        if refresh_stats and d["tipo"]!="plan":
            p["estadisticas"]=statistics(db,course,d["desde"],d["hasta"])
            p["fecha_captura"]=date.today().isoformat()
        db.execute("UPDATE institucional_demo SET contenido=?,revision=revision+1,estado=? WHERE id=?",
                   (json.dumps(p,ensure_ascii=False),"revisado" if review else "borrador",docid))
def sections(d):
    p=d["contenido"]
    rows=[("Centro",p["centro"]+" | "+p["codigo"]),("Periodo",p["curso"]+" | "+d["desde"]+" a "+d["hasta"]),
          ("Registro",f"Documento {d['id']} · revisión {d['revision']} · {d['estado']}")]
    if p["estadisticas"]:
        stats=p["estadisticas"]
        rows.append(("Indicadores agregados", "\n".join(f"{k}: {v}" for k,v in stats["totales"].items())))
        rows.append(("Matrículas por etapa", "\n".join(f"{k}: {v}" for k,v in stats["matriculas_por_etapa"].items()) or "Sin matrículas"))
        rows.append(("Nota metodológica","Captura: "+p["fecha_captura"]+". Datos registrados por fecha del evento o de creación; las citas se cuentan por fecha programada, no como realizadas. Un alumno puede figurar en varias etapas; no sumar como personas únicas. No constituye una estadística oficial ni garantiza anonimato."))
    return rows+list(p["campos"].items())
def preview(d):
    return "DEMOSTRACIÓN — NO OFICIAL\n"+MODELS[d["tipo"]][0]+"\n\n"+"\n\n".join(k+"\n"+v for k,v in sections(d))
def render(d,fmt):
    if d["estado"]!="revisado":
        raise ValueError("Revise el documento antes de exportar.")
    from informes import render_document
    return render_document(MODELS[d["tipo"]][0],sections(d),fmt)

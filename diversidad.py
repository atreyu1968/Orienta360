"""Registro auxiliar de apoyos educativos. Solo datos ficticios; no acredita NEAE."""
from datetime import date
from expediente import iso,clean
from solicitudes import active_enrolment
from curriculo_fp import make_reference,PREFIX
TABLES=("medidas_demo","medidas_revision_demo")
GENERAL=("Apoyo educativo","Necesidades de apoyo observadas","Accesibilidad","Coordinación educativa")
ESO=("Adaptación curricular propuesta","PEP propuesto","PDC propuesto","PROMECO propuesto")
FP=("Adaptación metodológica FP","Condiciones de evaluación FP","Apoyo FEOE")
TYPES=GENERAL+ESO+FP
RESULTS=("Pendiente de valorar","En progreso","Objetivo alcanzado","Requiere ajuste")
TRANSITIONS={"propuesta":("en_aplicacion","descartada"),"en_aplicacion":("en_aplicacion","finalizada"),"finalizada":(),"descartada":()}
DDL=(
"""CREATE TABLE IF NOT EXISTS medidas_demo (
 id INTEGER PRIMARY KEY,
 alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, tipo TEXT NOT NULL, barreras TEXT NOT NULL,
 objetivos TEXT NOT NULL, acciones TEXT NOT NULL, responsable TEXT NOT NULL,
 referencia TEXT NOT NULL, revision TEXT,
 estado TEXT NOT NULL CHECK(estado IN ('propuesta','en_aplicacion','finalizada','descartada')),
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS medidas_revision_demo (
 id INTEGER PRIMARY KEY, medida_id INTEGER NOT NULL REFERENCES medidas_demo(id),
 fecha TEXT NOT NULL, estado TEXT NOT NULL, resultado TEXT NOT NULL,
 nota TEXT NOT NULL, proxima TEXT)""",
"CREATE INDEX IF NOT EXISTS medidas_alumno ON medidas_demo(alumno_id,curso_id,estado)",
"CREATE INDEX IF NOT EXISTS medidas_revision ON medidas_revision_demo(medida_id,fecha,id)"
)
def install(db):
    for sql in DDL:
        db.execute(sql)
def stage_for(db,mid):
    return db.execute("""SELECT e.etapa FROM matriculas m JOIN grupos g ON g.id=m.grupo_id
        JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.id=?""",(mid,)).fetchone()[0]
def types_for(stage):
    return GENERAL+(ESO if stage=="ESO" else FP if stage in ("FPB","FPGM","FPGS") else ())
def validate_review(day,review):
    if review and iso(review)<day:
        raise ValueError("La revisión no puede ser anterior a la fecha de registro.")
    return review or None
def create_measure(db,aid,course,day,kind,barriers,goals,actions,owner,reference="",review="",curriculum=None):
    iso(day)
    review=validate_review(day,review)
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        if kind not in types_for(stage_for(db,mid)):
            raise ValueError("Tipo de medida incompatible con la enseñanza.")
        if curriculum is not None:
            if kind not in FP or reference.strip():
                raise ValueError("Seleccione referencia curricular o manual, no ambas.")
            reference=make_reference(db,aid,course,day,*curriculum)
        elif reference.startswith(PREFIX):
            raise ValueError("Utilice el selector curricular para referencias estructuradas.")
        if kind in FP and not reference.strip():
            raise ValueError("Indique módulo/RA/CE o contexto formativo FEOE afectado.")
        mid_measure=db.execute("""INSERT INTO medidas_demo(alumno_id,curso_id,matricula_id,fecha,tipo,barreras,objetivos,acciones,responsable,referencia,revision,estado)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,'propuesta')""",(aid,course,mid,day,kind,clean(barriers,2000,True),clean(goals,2000,True),
            clean(actions,4000,True),clean(owner,200,True),clean(reference,1000),review)).lastrowid
        db.execute("""INSERT INTO medidas_revision_demo(medida_id,fecha,estado,resultado,nota,proxima)
          VALUES (?,?,'propuesta','Pendiente de valorar','Registro inicial de propuesta',?)""",(mid_measure,day,review))
        return mid_measure
def listing(db,aid=None,course=None,state=None):
    return db.execute("""SELECT m.id,m.alumno_id,a.cial,c.inicio||'-'||c.fin,m.fecha,m.tipo,m.estado,COALESCE(m.revision,'')
       FROM medidas_demo m JOIN alumnado a ON a.id=m.alumno_id JOIN cursos_academicos c ON c.id=m.curso_id
       WHERE (? IS NULL OR m.alumno_id=?) AND (? IS NULL OR m.curso_id=?) AND (? IS NULL OR m.estado=?)
       ORDER BY m.fecha DESC,m.id DESC""",(aid,aid,course,course,state,state)).fetchall()
def detail(db,aid,mid):
    row=db.execute("""SELECT fecha,tipo,barreras,objetivos,acciones,responsable,referencia,revision,estado,curso_id
        FROM medidas_demo WHERE id=? AND alumno_id=?""",(mid,aid)).fetchone()
    if not row:
        raise ValueError("Medida inexistente.")
    notes=db.execute("SELECT fecha,estado,resultado,nota,proxima FROM medidas_revision_demo WHERE medida_id=? ORDER BY fecha,id",(mid,)).fetchall()
    return row,notes
def review_measure(db,aid,mid,day,state,result,note,next_review=""):
    iso(day)
    if result not in RESULTS:
        raise ValueError("Resultado no reconocido.")
    next_review=validate_review(day,next_review)
    if state in ("finalizada","descartada") and next_review:
        raise ValueError("Una medida finalizada o descartada no tiene revisión pendiente.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,notes=detail(db,aid,mid)
        if state not in TRANSITIONS[row[8]]:
            raise ValueError("Cambio de estado no permitido.")
        if day<max(row[0],notes[-1][0] if notes else row[0]):
            raise ValueError("Fecha anterior al último registro.")
        current=active_enrolment(db,aid,row[9],day)
        if row[1] not in types_for(stage_for(db,current)):
            raise ValueError("La enseñanza actual no admite esta medida.")
        if state=="en_aplicacion" and not next_review:
            raise ValueError("Indique próxima revisión.")
        db.execute("UPDATE medidas_demo SET estado=?,revision=? WHERE id=?",(state,next_review,mid))
        db.execute("""INSERT INTO medidas_revision_demo(medida_id,fecha,estado,resultado,nota,proxima)
          VALUES (?,?,?,?,?,?)""",(mid,day,state,result,clean(note,3000,True),next_review))
def pending(db,course,through):
    iso(through)
    return db.execute("""SELECT m.id,m.alumno_id,a.cial,m.tipo,m.revision,m.estado FROM medidas_demo m
      JOIN alumnado a ON a.id=m.alumno_id WHERE m.curso_id=? AND m.estado IN ('propuesta','en_aplicacion')
      AND m.revision IS NOT NULL AND m.revision<=? ORDER BY m.revision,m.id""",(course,through)).fetchall()

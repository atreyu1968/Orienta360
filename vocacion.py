"""Orientación académica y profesional: acompañamiento, no selección automática."""
from expediente import iso,clean
from solicitudes import active_enrolment
TABLES=("vocacion_demo","vocacion_eventos_demo")
ROUTES=("ESO","Bachillerato","FP Grado Básico","FP Grado Medio","FP Grado Superior","Universidad","Otras enseñanzas","Otras alternativas")
EVENTS=("Entrevista alumnado","Entrevista familia","Información de itinerarios","Comparación de alternativas","Plan individual","Decisión expresada","Seguimiento","Reprogramar revisión","Cierre")
DDL=(
"""CREATE TABLE IF NOT EXISTS vocacion_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id), matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, intereses TEXT NOT NULL, preferencias TEXT NOT NULL, objetivo TEXT NOT NULL,
 responsable TEXT NOT NULL, estado TEXT NOT NULL CHECK(estado IN ('abierto','cerrado')), revision TEXT,
 UNIQUE(id,alumno_id,curso_id),
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS vocacion_eventos_demo (
 id INTEGER PRIMARY KEY, caso_id INTEGER NOT NULL REFERENCES vocacion_demo(id), fecha TEXT NOT NULL,
 tipo TEXT NOT NULL, itinerario TEXT NOT NULL, nota TEXT NOT NULL, acuerdo TEXT NOT NULL, revision TEXT)""",
"CREATE UNIQUE INDEX IF NOT EXISTS vocacion_abierta ON vocacion_demo(alumno_id,curso_id) WHERE estado='abierto'",
"CREATE INDEX IF NOT EXISTS vocacion_revision ON vocacion_demo(curso_id,estado,revision)"
)
def install(db):
    for sql in DDL: db.execute(sql)
def create(db,aid,course,day,interests,preferences,goal,owner,review=""):
    iso(day)
    if review and iso(review)<day: raise ValueError("Revisión anterior al alta.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        if db.execute("SELECT 1 FROM vocacion_demo WHERE alumno_id=? AND curso_id=? AND estado='abierto'",(aid,course)).fetchone():
            raise ValueError("Ya existe un plan abierto en este curso.")
        return db.execute("""INSERT INTO vocacion_demo(alumno_id,curso_id,matricula_id,fecha,intereses,preferencias,objetivo,responsable,estado,revision)
            VALUES (?,?,?,?,?,?,?,?,'abierto',?)""",(aid,course,mid,day,clean(interests,1000,True),clean(preferences,1000),clean(goal,1000,True),clean(owner,200,True),review or None)).lastrowid
def get(db,aid,pid):
    row=db.execute("""SELECT curso_id,fecha,intereses,preferencias,objetivo,responsable,estado,revision
      FROM vocacion_demo WHERE id=? AND alumno_id=?""",(pid,aid)).fetchone()
    if not row: raise ValueError("Plan inexistente.")
    events=db.execute("""SELECT fecha,tipo,itinerario,nota,acuerdo,revision FROM vocacion_eventos_demo
       WHERE caso_id=? ORDER BY fecha,id""",(pid,)).fetchall()
    return row,events
def add_event(db,aid,pid,day,kind,note,agreement="",route="",review=""):
    iso(day)
    if kind not in EVENTS: raise ValueError("Actuación desconocida.")
    if route and route not in ROUTES: raise ValueError("Itinerario desconocido.")
    if kind in ("Comparación de alternativas","Decisión expresada") and not route:
        raise ValueError("Seleccione expresamente la alternativa examinada o decisión comunicada.")
    if kind=="Reprogramar revisión":
        if not review or iso(review)<day: raise ValueError("Indique una nueva fecha válida.")
    elif review: raise ValueError("Use Reprogramar revisión.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,events=get(db,aid,pid)
        if row[6]!="abierto" or day<max(row[1],events[-1][0] if events else row[1]):
            raise ValueError("Plan cerrado o fecha anterior al último registro.")
        active_enrolment(db,aid,row[0],day)
        nxt=None if kind=="Cierre" else review if kind=="Reprogramar revisión" else row[7]
        db.execute("UPDATE vocacion_demo SET estado=?,revision=? WHERE id=?",("cerrado" if kind=="Cierre" else "abierto",nxt,pid))
        db.execute("""INSERT INTO vocacion_eventos_demo(caso_id,fecha,tipo,itinerario,nota,acuerdo,revision)
          VALUES (?,?,?,?,?,?,?)""",(pid,day,kind,route,clean(note,1000,True),clean(agreement,1000),nxt))
def listing(db,course,state=None):
    return db.execute("""SELECT v.id,v.alumno_id,a.cial,a.apellidos||', '||a.nombre,v.fecha,v.estado,COALESCE(v.revision,'')
      FROM vocacion_demo v JOIN alumnado a ON a.id=v.alumno_id WHERE v.curso_id=? AND (? IS NULL OR v.estado=?)
      ORDER BY v.revision IS NULL,v.revision,v.id""",(course,state,state)).fetchall()
def pending(db,course):
    return db.execute("""SELECT revision,'','Revisión orientación',id,NULL,'','Consultar plan de orientación',estado
      FROM vocacion_demo WHERE curso_id=? AND estado='abierto' AND revision IS NOT NULL""",(course,)).fetchall()
CODE="ORI-09"
FIELDS=("Intereses y preferencias expresadas","Objetivos del plan","Alternativas y actuaciones registradas","Decisión expresada y próximos pasos")
def report_fields(db,aid,course,day,pid):
    row,events=get(db,aid,pid)
    if row[0]!=course or row[1]>day:
        raise ValueError("Plan incompatible con curso o fecha.")
    events=[e for e in events if e[0]<=day]
    lines=[f"{d} | {k} | {r or 'Sin itinerario'}: {n} | Acuerdos: {a or 'Sin consignar'}" for d,k,r,n,a,_ in events]
    decisions=[line for line,e in zip(lines,events) if e[1]=="Decisión expresada"]
    vals=dict(zip(FIELDS,(row[2]+"\nPreferencias: "+(row[3] or "No consignadas"),row[4]+"\nResponsable: "+row[5],
      "\n".join(lines) or "Sin actuaciones registradas hasta la fecha.",
      (decisions[-1] if decisions else "No consta decisión expresada.")+"\nRevisión a la fecha: "+((events[-1][5] or "No programada") if events else "Consultar planificación inicial."))))
    if any(len(v)>4000 for v in vals.values()):
        raise ValueError("Historial extenso: redacte el informe manualmente sin truncar registros.")
    return vals,{"id":pid,"fecha_corte":day}

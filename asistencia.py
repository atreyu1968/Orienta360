"""Seguimiento educativo de absentismo y continuidad formativa, solo datos ficticios."""
from expediente import iso,clean
from solicitudes import active_enrolment
TABLES=("asistencia_casos_demo","asistencia_eventos_demo")
SOURCE="https://www.gobiernodecanarias.org/boc/2018/242/001.html"
INDEX="https://www.gobiernodecanarias.org/educacion/web/servicios/inspeccion_educativa/normativa_clasificada/organizacion_funcionamiento/instrucciones/index.html"
KINDS=("Absentismo comunicado","Prevención del abandono","Continuidad y reincorporación")
EVENTS=("Entrevista alumnado","Entrevista familia","Coordinación tutoría","Coordinación Jefatura","Coordinación externa","Orientación formativa","Revisión de asistencia","Reprogramar revisión","Cierre del seguimiento")
DDL=(
"""CREATE TABLE IF NOT EXISTS asistencia_casos_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id), matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, tipo TEXT NOT NULL, origen TEXT NOT NULL, objetivo TEXT NOT NULL,
 responsable TEXT NOT NULL, estado TEXT NOT NULL CHECK(estado IN ('abierto','cerrado')),
 revision TEXT,
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS asistencia_eventos_demo (
 id INTEGER PRIMARY KEY, caso_id INTEGER NOT NULL REFERENCES asistencia_casos_demo(id),
 fecha TEXT NOT NULL,tipo TEXT NOT NULL,nota TEXT NOT NULL,acuerdos TEXT NOT NULL,
 desde TEXT,hasta TEXT,sesiones INTEGER,injustificadas INTEGER,fuente TEXT NOT NULL,revision TEXT,
 CHECK((sesiones IS NULL AND injustificadas IS NULL) OR
 (sesiones>0 AND injustificadas>=0 AND injustificadas<=sesiones)))""",
"CREATE INDEX IF NOT EXISTS asistencia_revision ON asistencia_casos_demo(curso_id,estado,revision)"
)
def install(db):
    for sql in DDL: db.execute(sql)
def create(db,aid,course,day,kind,origin,goal,owner,review=""):
    iso(day)
    if kind not in KINDS: raise ValueError("Tipo desconocido.")
    if review and iso(review)<day: raise ValueError("Revisión anterior al alta.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        if db.execute("SELECT 1 FROM asistencia_casos_demo WHERE alumno_id=? AND curso_id=? AND estado='abierto'",(aid,course)).fetchone():
            raise ValueError("Ya existe un seguimiento abierto de asistencia o continuidad en este curso.")
        return db.execute("""INSERT INTO asistencia_casos_demo(alumno_id,curso_id,matricula_id,fecha,tipo,origen,objetivo,responsable,estado,revision)
          VALUES (?,?,?,?,?,?,?,?,'abierto',?)""",(aid,course,mid,day,kind,clean(origin,300,True),clean(goal,2000,True),clean(owner,200,True),review or None)).lastrowid
def get(db,aid,cid):
    row=db.execute("""SELECT curso_id,fecha,tipo,origen,objetivo,responsable,estado,revision
      FROM asistencia_casos_demo WHERE id=? AND alumno_id=?""",(cid,aid)).fetchone()
    if not row: raise ValueError("Seguimiento inexistente.")
    events=db.execute("""SELECT fecha,tipo,nota,acuerdos,desde,hasta,sesiones,injustificadas,fuente,revision
      FROM asistencia_eventos_demo WHERE caso_id=? ORDER BY fecha,id""",(cid,)).fetchall()
    return row,events
def add_event(db,aid,cid,day,kind,note,agreements="",review="",start="",end="",total=None,unjustified=None,source=""):
    iso(day)
    if kind not in EVENTS: raise ValueError("Actuación desconocida.")
    if kind=="Revisión de asistencia":
        iso(start);iso(end)
        if not start<=end<=day or type(total) is not int or type(unjustified) is not int or not 0<=unjustified<=total or total<=0:
            raise ValueError("Periodo o recuento incorrecto.")
        source=clean(source,300,True)
        if not source.startswith("DEMO-"): raise ValueError("Fuente ficticia DEMO- obligatoria.")
    elif start or end or total is not None or unjustified is not None or source:
        raise ValueError("Los recuentos solo se introducen en revisión de asistencia.")
    if kind=="Reprogramar revisión":
        if not review or iso(review)<day: raise ValueError("Indique una próxima fecha válida.")
    elif review: raise ValueError("Use Reprogramar revisión para cambiar la fecha.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,events=get(db,aid,cid)
        if row[6]!="abierto" or day<max(row[1],events[-1][0] if events else row[1]):
            raise ValueError("Seguimiento cerrado o fecha anterior al último registro.")
        active_enrolment(db,aid,row[0],day)
        if kind=="Revisión de asistencia":
            year=db.execute("SELECT inicio FROM cursos_academicos WHERE id=?",(row[0],)).fetchone()[0]
            if start<f"{year}-09-01": raise ValueError("Periodo anterior al curso.")
        next_date=None if kind=="Cierre del seguimiento" else review if kind=="Reprogramar revisión" else row[7]
        db.execute("UPDATE asistencia_casos_demo SET estado=?,revision=? WHERE id=?",("cerrado" if kind=="Cierre del seguimiento" else "abierto",next_date,cid))
        db.execute("""INSERT INTO asistencia_eventos_demo(caso_id,fecha,tipo,nota,acuerdos,desde,hasta,sesiones,injustificadas,fuente,revision)
         VALUES (?,?,?,?,?,?,?,?,?,?,?)""",(cid,day,kind,clean(note,2000,True),clean(agreements,2000),start or None,end or None,total,unjustified,source,next_date))
def listing(db,course,state=None):
    return db.execute("""SELECT c.id,c.alumno_id,a.cial,a.apellidos||', '||a.nombre,c.tipo,c.fecha,c.estado,COALESCE(c.revision,'')
       FROM asistencia_casos_demo c JOIN alumnado a ON a.id=c.alumno_id WHERE c.curso_id=?
       AND (? IS NULL OR c.estado=?) ORDER BY c.revision IS NULL,c.revision,c.id""",(course,state,state)).fetchall()
def pending(db,course):
    return db.execute("""SELECT revision,'','Revisión asistencia',id,NULL,'','Consultar seguimiento educativo',estado
      FROM asistencia_casos_demo WHERE curso_id=? AND estado='abierto' AND revision IS NOT NULL""",(course,)).fetchall()

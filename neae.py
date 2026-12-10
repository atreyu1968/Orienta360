"""Censo auxiliar de seguimiento NEAE. Solo datos ficticios; no acredita necesidades."""
from expediente import iso,clean
from solicitudes import active_enrolment
from psicopedagogia_aux import PROP,DICT,UPDATE,PIP
TABLES=("neae_demo","neae_eventos_demo")
STATES=("pendiente_documentacion","seguimiento","cerrado")
DOCS=(PIP,PROP,DICT,UPDATE)
DDL=(
"""CREATE TABLE IF NOT EXISTS neae_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id), matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, estado TEXT NOT NULL CHECK(estado IN ('pendiente_documentacion','seguimiento','cerrado')),
 informe_id INTEGER REFERENCES informes_demo(id), referencia_externa TEXT NOT NULL,
 necesidades TEXT NOT NULL, respuesta TEXT NOT NULL, responsable TEXT NOT NULL,
 revision TEXT, fundamento_revision TEXT NOT NULL,
 UNIQUE(alumno_id,curso_id),
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS neae_eventos_demo (
 id INTEGER PRIMARY KEY, neae_id INTEGER NOT NULL REFERENCES neae_demo(id),
 fecha TEXT NOT NULL, estado TEXT NOT NULL, nota TEXT NOT NULL,
 informe_id INTEGER REFERENCES informes_demo(id), referencia_externa TEXT NOT NULL,
 necesidades TEXT NOT NULL,respuesta TEXT NOT NULL,responsable TEXT NOT NULL,
 revision TEXT,fundamento_revision TEXT NOT NULL)""",
"CREATE INDEX IF NOT EXISTS neae_revision ON neae_demo(curso_id,estado,revision)"
)
def install(db):
    for sql in DDL:
        db.execute(sql)
def reports(db,aid,day):
    iso(day)
    return db.execute("""SELECT id,fecha,codigo FROM informes_demo WHERE alumno_id=? AND fecha<=?
      AND estado='revisado' AND codigo IN (?,?,?,?) ORDER BY fecha DESC,id DESC""",(aid,day,*DOCS)).fetchall()
def values(db,aid,day,state,report,external,needs,response,owner,review,basis):
    iso(day)
    if state not in STATES:
        raise ValueError("Estado desconocido.")
    if report is not None and not any(r[0]==report for r in reports(db,aid,day)):
        raise ValueError("Informe no compatible: debe ser revisado, del mismo alumno y no posterior.")
    external=clean(external,300)
    if external and not external.startswith("DEMO-"):
        raise ValueError("Referencia externa ficticia: debe comenzar por DEMO-.")
    if report is not None and external:
        raise ValueError("Seleccione un origen documental, no dos.")
    if state=="seguimiento" and report is None and not external:
        raise ValueError("El seguimiento requiere una referencia documental de prueba.")
    if state=="cerrado" and review:
        raise ValueError("Un seguimiento cerrado no tiene revisión pendiente.")
    if review and iso(review)<day:
        raise ValueError("Revisión anterior al registro.")
    basis=clean(basis,500,required=bool(review))
    if state=="seguimiento" and not review:
        raise ValueError("Indique una próxima revisión de seguimiento.")
    return (state,report,external,clean(needs,2000,True),clean(response,2000,True),clean(owner,200,True),review or None,basis)
def create(db,aid,course,day,state,report=None,external="",needs="",response="",owner="",review="",basis=""):
    if state=="cerrado":
        raise ValueError("No se crea un seguimiento cerrado.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        v=values(db,aid,day,state,report,external,needs,response,owner,review,basis)
        nid=db.execute("""INSERT INTO neae_demo(alumno_id,curso_id,matricula_id,fecha,estado,informe_id,
           referencia_externa,necesidades,respuesta,responsable,revision,fundamento_revision)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",(aid,course,mid,day,*v)).lastrowid
        append(db,nid,day,"Alta de seguimiento auxiliar",v)
        return nid
def append(db,nid,day,note,v):
    db.execute("""INSERT INTO neae_eventos_demo(neae_id,fecha,nota,estado,informe_id,referencia_externa,
      necesidades,respuesta,responsable,revision,fundamento_revision) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
      (nid,day,note,*v))
def get(db,aid,nid):
    row=db.execute("""SELECT curso_id,fecha,estado,informe_id,referencia_externa,necesidades,respuesta,
      responsable,revision,fundamento_revision FROM neae_demo WHERE id=? AND alumno_id=?""",(nid,aid)).fetchone()
    if not row:
        raise ValueError("Seguimiento inexistente.")
    events=db.execute("""SELECT fecha,estado,nota,informe_id,referencia_externa,necesidades,respuesta,
      responsable,revision,fundamento_revision FROM neae_eventos_demo WHERE neae_id=? ORDER BY fecha,id""",(nid,)).fetchall()
    return row,events
def update(db,aid,nid,day,note,state,report=None,external="",needs="",response="",owner="",review="",basis=""):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,events=get(db,aid,nid)
        iso(day)
        if row[2]=="cerrado" or day<events[-1][0]:
            raise ValueError("Seguimiento cerrado o fecha anterior al último registro.")
        active_enrolment(db,aid,row[0],day)
        v=values(db,aid,day,state,report,external,needs,response,owner,review,basis)
        db.execute("""UPDATE neae_demo SET estado=?,informe_id=?,referencia_externa=?,necesidades=?,
         respuesta=?,responsable=?,revision=?,fundamento_revision=? WHERE id=?""",(*v,nid))
        append(db,nid,day,clean(note,2000,True),v)
def listing(db,course=None,aid=None,state=None):
    return db.execute("""SELECT n.id,n.alumno_id,a.cial,a.apellidos||', '||a.nombre,c.inicio||'-'||c.fin,
      n.estado,COALESCE(n.revision,''),n.informe_id,n.referencia_externa
      FROM neae_demo n JOIN alumnado a ON a.id=n.alumno_id JOIN cursos_academicos c ON c.id=n.curso_id
      WHERE (? IS NULL OR n.curso_id=?) AND (? IS NULL OR n.alumno_id=?) AND (? IS NULL OR n.estado=?)
      ORDER BY n.revision IS NULL,n.revision,a.apellidos,a.nombre""",(course,course,aid,aid,state,state)).fetchall()
def pending(db,course):
    return db.execute("""SELECT n.revision,'','Revisión NEAE',n.id,n.alumno_id,COALESCE(a.cial,''),
     'Seguimiento educativo reservado',n.estado FROM neae_demo n JOIN alumnado a ON a.id=n.alumno_id
     WHERE n.curso_id=? AND n.estado!='cerrado' AND n.revision IS NOT NULL""",(course,)).fetchall()
def measures(db,aid,nid):
    row,_=get(db,aid,nid)
    return db.execute("""SELECT id,tipo,estado,revision FROM medidas_demo WHERE alumno_id=? AND curso_id=?
      ORDER BY fecha DESC,id DESC""",(aid,row[0])).fetchall()

"""Solicitudes, representantes y documentos de ejemplo. Exclusivamente datos sintéticos."""
from datetime import date
import hashlib
from expediente import iso,clean

TABLES=("solicitudes","solicitud_eventos","representantes","adjuntos")
ORIGINS=("Tutoría","Equipo docente","Familia","Alumnado","Dirección","Orientación")
PRIORITIES=("Ordinaria","Preferente","Urgente")
DDL=(
"""CREATE TABLE IF NOT EXISTS solicitudes (
 id INTEGER PRIMARY KEY,
 alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL,
 origen TEXT NOT NULL,
 motivo TEXT NOT NULL,
 prioridad TEXT NOT NULL CHECK(prioridad IN ('Ordinaria','Preferente','Urgente')),
 estado TEXT NOT NULL DEFAULT 'recibida' CHECK(estado IN ('recibida','en_revision','en_intervencion','cerrada','archivada')),
 intervencion_id INTEGER REFERENCES intervenciones(id),
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id)
)""",
"""CREATE TABLE IF NOT EXISTS solicitud_eventos (
 id INTEGER PRIMARY KEY,
 solicitud_id INTEGER NOT NULL REFERENCES solicitudes(id),
 fecha TEXT NOT NULL,
 estado TEXT NOT NULL,
 nota TEXT NOT NULL
)""",
"""CREATE TABLE IF NOT EXISTS representantes (
 id INTEGER PRIMARY KEY,
 alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 nombre TEXT NOT NULL,
 vinculo TEXT NOT NULL,
 representacion TEXT NOT NULL CHECK(representacion IN ('pendiente','verificada','no_acreditada')),
 UNIQUE(alumno_id,nombre,vinculo)
)""",
"""CREATE TABLE IF NOT EXISTS adjuntos (
 id INTEGER PRIMARY KEY,
 alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 fecha TEXT NOT NULL,
 nombre TEXT NOT NULL,
 mime TEXT NOT NULL,
 sha256 TEXT NOT NULL,
 contenido BLOB NOT NULL CHECK(length(contenido)<=1048576),
 UNIQUE(alumno_id,curso_id,sha256)
)""",
"CREATE INDEX IF NOT EXISTS solicitudes_curso_estado ON solicitudes(curso_id,estado,prioridad)",
"CREATE INDEX IF NOT EXISTS eventos_solicitud ON solicitud_eventos(solicitud_id,fecha,id)"
)
TRANSITIONS={"recibida":("en_revision","archivada"),"en_revision":("en_intervencion","archivada"),"en_intervencion":("cerrada",),"cerrada":(),"archivada":()}

def install(db):
    for sql in DDL:
        db.execute(sql)

def student_demo(db,aid):
    row=db.execute("SELECT cial,nombre,apellidos FROM alumnado WHERE id=?",(aid,)).fetchone()
    if not row or not ((row[0] or "").startswith("Z00Z") and row[1].startswith("FICTICIO") and row[2]=="PRUEBA"):
        raise ValueError("Solo expediente sintético de demostración.")

def active_enrolment(db,aid,course,day):
    student_demo(db,aid)
    iso(day)
    c=db.execute("SELECT inicio,estado FROM cursos_academicos WHERE id=?",(course,)).fetchone()
    if not c or c[1]!="activo" or not date(c[0],9,1)<=date.fromisoformat(day)<=date(c[0]+1,8,31):
        raise ValueError("Fecha fuera del curso activo.")
    rows=db.execute("""SELECT id FROM matriculas WHERE alumno_id=? AND curso_id=?
        AND fecha_alta<=? AND (fecha_baja IS NULL OR fecha_baja>=?)""",(aid,course,day,day)).fetchall()
    if len(rows)!=1:
        raise ValueError("Se requiere una matrícula válida y no ambigua.")
    return rows[0][0]

def new_request(db,aid,course,day,origin,reason,priority="Ordinaria"):
    if origin not in ORIGINS or priority not in PRIORITIES:
        raise ValueError("Origen o prioridad no válidos.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        sid=db.execute("""INSERT INTO solicitudes(alumno_id,curso_id,matricula_id,fecha,origen,motivo,prioridad)
            VALUES (?,?,?,?,?,?,?)""",(aid,course,mid,day,origin,clean(reason,2000,True),priority)).lastrowid
        db.execute("INSERT INTO solicitud_eventos(solicitud_id,fecha,estado,nota) VALUES (?,?,'recibida',?)",(sid,day,"Registro inicial"))
        return sid

def requests(db,aid=None,course=None,status=None):
    return db.execute("""SELECT s.id,a.cial,a.nombre,c.inicio||'-'||c.fin,s.fecha,s.origen,s.prioridad,s.estado,s.motivo,s.intervencion_id
        FROM solicitudes s JOIN alumnado a ON a.id=s.alumno_id JOIN cursos_academicos c ON c.id=s.curso_id
        WHERE (? IS NULL OR s.alumno_id=?) AND (? IS NULL OR s.curso_id=?) AND (? IS NULL OR s.estado=?)
        ORDER BY CASE s.prioridad WHEN 'Urgente' THEN 0 WHEN 'Preferente' THEN 1 ELSE 2 END,s.fecha,s.id""",
        (aid,aid,course,course,status,status)).fetchall()

def request_events(db,aid,sid):
    return db.execute("""SELECT e.fecha,e.estado,e.nota FROM solicitud_eventos e JOIN solicitudes s ON s.id=e.solicitud_id
        WHERE s.alumno_id=? AND s.id=? ORDER BY e.fecha,e.id""",(aid,sid)).fetchall()

def transition(db,aid,sid,day,status,note,intervention=None):
    iso(day)
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("""SELECT s.curso_id,s.estado,s.intervencion_id,s.fecha,c.estado,c.inicio
            FROM solicitudes s JOIN cursos_academicos c ON c.id=s.curso_id WHERE s.id=? AND s.alumno_id=?""",(sid,aid)).fetchone()
        if not row or row[4]!="activo" or status not in TRANSITIONS[row[1]]:
            raise ValueError("Transición no permitida.")
        last=db.execute("SELECT max(fecha) FROM solicitud_eventos WHERE solicitud_id=?",(sid,)).fetchone()[0]
        if day<max(row[3],last or row[3]) or date.fromisoformat(day)>date(row[5]+1,8,31):
            raise ValueError("Fecha incompatible.")
        linked=row[2]
        if status=="en_intervencion":
            act=db.execute("SELECT fecha FROM intervenciones WHERE id=? AND alumno_id=? AND curso_id=? AND estado='abierta'",(intervention,aid,row[0])).fetchone()
            if not act or not row[3]<=act[0]<=day:
                raise ValueError("Seleccione una actuación abierta del mismo alumno y curso posterior a la solicitud.")
            linked=intervention
        elif status=="cerrada":
            if not linked or not db.execute("SELECT 1 FROM intervenciones WHERE id=? AND estado='cerrada'",(linked,)).fetchone():
                raise ValueError("Cierre primero la actuación vinculada.")
        elif intervention is not None:
            raise ValueError("Solo se vincula una actuación al iniciar intervención.")
        db.execute("UPDATE solicitudes SET estado=?,intervencion_id=? WHERE id=?",(status,linked,sid))
        db.execute("INSERT INTO solicitud_eventos(solicitud_id,fecha,estado,nota) VALUES (?,?,?,?)",(sid,day,status,clean(note,2000,True)))

def representatives(db,aid):
    return db.execute("SELECT id,nombre,vinculo,representacion FROM representantes WHERE alumno_id=? ORDER BY id",(aid,)).fetchall()

def add_representative(db,aid,name,relation,status):
    student_demo(db,aid)
    if not name.startswith("FICTICIO ") or relation not in ("Madre","Padre","Tutor legal","Otro") or status not in ("pendiente","verificada","no_acreditada"):
        raise ValueError("Solo representantes ficticios; vínculo y estado requeridos.")
    with db:
        return db.execute("INSERT INTO representantes(alumno_id,nombre,vinculo,representacion) VALUES (?,?,?,?)",(aid,clean(name,120,True),relation,status)).lastrowid

def add_sample_attachment(db,aid,course,day):
    """Genera un adjunto fijo en memoria, sin aceptar archivos de usuario."""
    payload=b"ORIENTA360 - DOCUMENTO EXCLUSIVAMENTE FICTICIO DE DEMOSTRACION.\n"
    digest=hashlib.sha256(payload).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        active_enrolment(db,aid,course,day)
        return db.execute("""INSERT INTO adjuntos(alumno_id,curso_id,fecha,nombre,mime,sha256,contenido)
            VALUES (?,?,?,?,?,?,?)""",(aid,course,day,"ejemplo-ficticio.txt","text/plain",digest,payload)).lastrowid

def attachments(db,aid):
    return db.execute("""SELECT d.id,c.inicio||'-'||c.fin,d.fecha,d.nombre,length(d.contenido),d.sha256
        FROM adjuntos d JOIN cursos_academicos c ON c.id=d.curso_id WHERE d.alumno_id=? ORDER BY d.fecha,d.id""",(aid,)).fetchall()

def read_attachment(db,aid,did):
    row=db.execute("SELECT contenido,sha256 FROM adjuntos WHERE id=? AND alumno_id=?",(did,aid)).fetchone()
    if not row or hashlib.sha256(row[0]).hexdigest()!=row[1]:
        raise ValueError("Documento inexistente o integridad incorrecta.")
    return row[0]

"""Registro administrativo auxiliar de actuaciones, solo datos ficticios.
No activa protocolos, no clasifica riesgo, no sustituye comunicaciones urgentes.
"""
from expediente import iso,clean
from solicitudes import active_enrolment
from datetime import date
TABLES=("protocolos_demo","protocolos_eventos_demo")
INDEX="https://www.gobiernodecanarias.org/educacion/web/servicios/inspeccion_educativa/normativa_clasificada/orientaciones_programas_protocolos/protocolos/"
BASE="https://www.gobiernodecanarias.org/educacion/web/"
DECREE="https://www.gobiernodecanarias.org/boc/2026/223/3844.html"
SOURCES={
 "Acoso escolar y ciberacoso":BASE+"servicios/prevencion-acoso-escolar/marco-general-actuacion-acoso-escolar/index.html",
 "Intervención ante riesgo suicida":BASE+"alumnado-familias/protocolos/formularios_intervencion/",
 "Desprotección de infancia y adolescencia":INDEX,
 "Violencia de género":INDEX,
 "Acompañamiento al alumnado trans y diversidad de género":BASE+"ensenanzas/atencion-a-la-diversidad/protocolo-trans/index.html"
}
STATES=("seguimiento","cerrado")
EVENTS=("Constancia de actuación","Coordinación","Comunicación registrada","Documento de referencia","Revisión programada","Cierre comunicado")
ROLES=("Dirección","Orientación","Coordinación de bienestar y protección","Tutoría","Otro profesional autorizado")
DDL=(
"""CREATE TABLE IF NOT EXISTS protocolos_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id), matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, tipo TEXT NOT NULL, fuente TEXT NOT NULL, fuente_version TEXT NOT NULL,
 referencia TEXT NOT NULL, responsable TEXT NOT NULL, estado TEXT NOT NULL CHECK(estado IN ('seguimiento','cerrado')),
 revision TEXT, fundamento TEXT NOT NULL,
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS protocolos_eventos_demo (
 id INTEGER PRIMARY KEY, protocolo_id INTEGER NOT NULL REFERENCES protocolos_demo(id),
 fecha TEXT NOT NULL, tipo TEXT NOT NULL, responsable TEXT NOT NULL,
 referencia TEXT NOT NULL, nota TEXT NOT NULL, revision TEXT, fundamento TEXT NOT NULL)""",
"CREATE INDEX IF NOT EXISTS protocolo_revision ON protocolos_demo(curso_id,estado,revision)"
)
def install(db):
    for sql in DDL:
        db.execute(sql)
def ref(value):
    value=clean(value,160,True)
    if not value.startswith("DEMO-"):
        raise ValueError("Referencia exclusivamente ficticia DEMO-. No introduzca registros reales.")
    return value
def review_fields(day,review,basis):
    if review and iso(review)<day:
        raise ValueError("Fecha de revisión anterior a la actuación.")
    return review or None,clean(basis,500,required=bool(review))
def role(value):
    if value not in ROLES:
        raise ValueError("Seleccione la función profesional que consta en la actuación ficticia.")
    return value
def create(db,aid,course,day,kind,reference,owner,source_version,review="",basis=""):
    iso(day)
    if kind not in SOURCES:
        raise ValueError("Procedimiento no catalogado.")
    reference,owner=ref(reference),role(owner)
    version=clean(source_version,300,True)
    review,basis=review_fields(day,review,basis)
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=active_enrolment(db,aid,course,day)
        pid=db.execute("""INSERT INTO protocolos_demo(alumno_id,curso_id,matricula_id,fecha,tipo,fuente,fuente_version,
         referencia,responsable,estado,revision,fundamento) VALUES (?,?,?,?,?,?,?,?,?,'seguimiento',?,?)""",
         (aid,course,mid,day,kind,SOURCES[kind],version,reference,owner,review,basis)).lastrowid
        db.execute("""INSERT INTO protocolos_eventos_demo(protocolo_id,fecha,tipo,responsable,referencia,nota,revision,fundamento)
           VALUES (?,?,'Constancia de actuación',?,?,'Alta auxiliar; no activa un protocolo oficial.',?,?)""",(pid,day,owner,reference,review,basis))
        return pid
def get(db,aid,pid):
    row=db.execute("""SELECT curso_id,fecha,tipo,fuente,fuente_version,referencia,responsable,estado,revision,fundamento
      FROM protocolos_demo WHERE id=? AND alumno_id=?""",(pid,aid)).fetchone()
    if not row:
        raise ValueError("Registro inexistente.")
    events=db.execute("""SELECT fecha,tipo,responsable,referencia,nota,revision,fundamento
       FROM protocolos_eventos_demo WHERE protocolo_id=? ORDER BY fecha,id""",(pid,)).fetchall()
    return row,events
def add_event(db,aid,pid,day,kind,owner,reference,note,review="",basis=""):
    iso(day)
    if kind not in EVENTS:
        raise ValueError("Tipo de actuación desconocido.")
    owner,reference=role(owner),ref(reference)
    note=clean(note,1000,True)
    review,basis=review_fields(day,review,basis)
    if kind=="Cierre comunicado" and review:
        raise ValueError("El cierre comunicado no admite revisión pendiente.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,events=get(db,aid,pid)
        if row[7]=="cerrado" or day<events[-1][0]:
            raise ValueError("Registro cerrado o fecha anterior a la última actuación.")
        active_enrolment(db,aid,row[0],day)
        # Una actuación ordinaria no retira inadvertidamente un aviso existente.
        if kind not in ("Revisión programada","Cierre comunicado"):
            if review or basis:
                raise ValueError("Utilice Revisión programada para modificar la agenda.")
            review,basis=row[8],row[9]
        state="cerrado" if kind=="Cierre comunicado" else "seguimiento"
        if kind=="Revisión programada" and not review:
            raise ValueError("Indique una fecha y su fundamento.")
        db.execute("UPDATE protocolos_demo SET estado=?,revision=?,fundamento=? WHERE id=?",(state,review,basis,pid))
        db.execute("""INSERT INTO protocolos_eventos_demo(protocolo_id,fecha,tipo,responsable,referencia,nota,revision,fundamento)
          VALUES (?,?,?,?,?,?,?,?)""",(pid,day,kind,owner,reference,note,review,basis))
def listing(db,course,state=None):
    return db.execute("""SELECT p.id,p.alumno_id,a.cial,p.tipo,p.fecha,p.estado,COALESCE(p.revision,'')
      FROM protocolos_demo p JOIN alumnado a ON a.id=p.alumno_id WHERE p.curso_id=?
      AND (? IS NULL OR p.estado=?) ORDER BY p.revision IS NULL,p.revision,p.id""",(course,state,state)).fetchall()
def pending(db,course):
    # No revelar tipo de protocolo ni CIAL en el escritorio general.
    return db.execute("""SELECT revision,'','Revisión reservada',id,NULL,'','Consultar módulo reservado',estado
      FROM protocolos_demo WHERE curso_id=? AND estado='seguimiento' AND revision IS NOT NULL""",(course,)).fetchall()

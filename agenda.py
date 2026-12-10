"""Agenda local y bandeja de trabajo, exclusivamente para datos ficticios."""
from datetime import date, datetime
from expediente import iso,clean
from solicitudes import active_enrolment
from neae import pending as neae_pending
from protocolos import pending as protocolos_pending
from asistencia import pending as asistencia_pending
from vocacion import pending as vocacion_pending
from tutoria import pending as tutoria_pending
TABLES=("agenda_demo","agenda_eventos_demo")
KINDS=("Entrevista alumnado","Entrevista familia","Reunión docente","Coordinación externa","Tarea de departamento","Otra actuación")
DDL=(
"""CREATE TABLE IF NOT EXISTS agenda_demo (
 id INTEGER PRIMARY KEY, curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 alumno_id INTEGER REFERENCES alumnado(id), fecha TEXT NOT NULL, hora TEXT NOT NULL,
 tipo TEXT NOT NULL, titulo TEXT NOT NULL, nota TEXT NOT NULL,
 estado TEXT NOT NULL CHECK(estado IN ('pendiente','realizada','cancelada')),
 matricula_id INTEGER,
 CHECK((alumno_id IS NULL AND matricula_id IS NULL) OR (alumno_id IS NOT NULL AND matricula_id IS NOT NULL)),
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS agenda_eventos_demo (
 id INTEGER PRIMARY KEY, cita_id INTEGER NOT NULL REFERENCES agenda_demo(id),
 fecha TEXT NOT NULL, evento TEXT NOT NULL, nota TEXT NOT NULL)""",
"CREATE INDEX IF NOT EXISTS agenda_fecha ON agenda_demo(curso_id,estado,fecha,hora)"
)
def install(db):
    for sql in DDL:
        db.execute(sql)
def check_slot(db,course,day,hour,aid):
    iso(day)
    if datetime.strptime(hour,"%H:%M").strftime("%H:%M")!=hour:
        raise ValueError("Hora requerida: HH:MM.")
    row=db.execute("SELECT inicio,estado FROM cursos_academicos WHERE id=?",(course,)).fetchone()
    if not row or row[1]!="activo" or not date(row[0],9,1)<=date.fromisoformat(day)<=date(row[0]+1,8,31):
        raise ValueError("Fecha fuera del curso activo.")
    return active_enrolment(db,aid,course,day) if aid is not None else None
def create_task(db,course,day,hour,kind,title,note="",aid=None):
    if kind not in KINDS:
        raise ValueError("Tipo de cita no reconocido.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=check_slot(db,course,day,hour,aid)
        tid=db.execute("""INSERT INTO agenda_demo(curso_id,alumno_id,fecha,hora,tipo,titulo,nota,estado,matricula_id)
         VALUES (?,?,?,?,?,?,?,'pendiente',?)""",(course,aid,day,hour,kind,clean(title,180,True),clean(note,2000),mid)).lastrowid
        db.execute("INSERT INTO agenda_eventos_demo(cita_id,fecha,evento,nota) VALUES (?,?,'creada',?)",(tid,date.today().isoformat(),day+" "+hour))
        return tid
def task_detail(db,course,tid):
    row=db.execute("SELECT id,alumno_id,fecha,hora,tipo,titulo,nota,estado FROM agenda_demo WHERE id=? AND curso_id=?",(tid,course)).fetchone()
    if not row:
        raise ValueError("Cita inexistente para este curso.")
    events=db.execute("SELECT fecha,evento,nota FROM agenda_eventos_demo WHERE cita_id=? ORDER BY id",(tid,)).fetchall()
    return row,events
def reschedule(db,course,tid,day,hour,reason):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,_=task_detail(db,course,tid)
        if row[7]!="pendiente":
            raise ValueError("Solo se pueden reprogramar citas pendientes.")
        mid=check_slot(db,course,day,hour,row[1])
        db.execute("UPDATE agenda_demo SET fecha=?,hora=?,matricula_id=? WHERE id=?",(day,hour,mid,tid))
        db.execute("INSERT INTO agenda_eventos_demo(cita_id,fecha,evento,nota) VALUES (?,?,'reprogramada',?)",
                   (tid,date.today().isoformat(),clean(reason,1000,True)+" | "+row[2]+" "+row[3]+" → "+day+" "+hour))
def finish_task(db,course,tid,state,reason):
    if state not in ("realizada","cancelada"):
        raise ValueError("Estado final incorrecto.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row,_=task_detail(db,course,tid)
        if row[7]!="pendiente" or db.execute("SELECT estado FROM cursos_academicos WHERE id=?",(course,)).fetchone()[0]!="activo":
            raise ValueError("La cita ya está cerrada o pertenece a otro curso.")
        if state=="realizada" and row[2]>date.today().isoformat():
            raise ValueError("No se puede marcar como realizada una cita futura.")
        db.execute("UPDATE agenda_demo SET estado=? WHERE id=?",(state,tid))
        db.execute("INSERT INTO agenda_eventos_demo(cita_id,fecha,evento,nota) VALUES (?,?,?,?)",(tid,date.today().isoformat(),state,clean(reason,1000,True)))
def dashboard(db,course,today):
    iso(today)
    queries={
      "Solicitudes pendientes":"SELECT count(*) FROM solicitudes WHERE curso_id=? AND estado IN ('recibida','en_revision','en_intervencion')",
      "Informes en borrador":"SELECT count(*) FROM informes_demo WHERE curso_id=? AND estado='borrador'",
      "Intervenciones abiertas":"SELECT count(*) FROM intervenciones WHERE curso_id=? AND estado='abierta'",
      "Medidas activas":"SELECT count(*) FROM medidas_demo WHERE curso_id=? AND estado IN ('propuesta','en_aplicacion')",
      "Citas pendientes":"SELECT count(*) FROM agenda_demo WHERE curso_id=? AND estado='pendiente'"
    }
    out={k:db.execute(sql,(course,)).fetchone()[0] for k,sql in queries.items()}
    out["Revisiones vencidas"] = sum(r[0]<today for r in worklist(db,course) if r[2] in ("Revisión intervención","Revisión medida","Revisión NEAE","Revisión reservada","Revisión asistencia","Revisión orientación","Revisión coordinación"))
    return out
def worklist(db,course,through=None,include_closed=False):
    """Filas: fecha,hora,tipo,id de origen,alumno_id,CIAL,título,estado.
    Las revisiones son consultas de los registros originales, nunca citas duplicadas."""
    if through:
        iso(through)
    rows=db.execute("""SELECT a.fecha,a.hora,'Cita / tarea',a.id,a.alumno_id,COALESCE(s.cial,''),a.titulo,a.estado
      FROM agenda_demo a LEFT JOIN alumnado s ON s.id=a.alumno_id WHERE a.curso_id=? AND (? OR a.estado='pendiente')
      UNION ALL
      SELECT d.revision,'','Revisión intervención',i.id,i.alumno_id,COALESCE(s.cial,''),i.categoria,i.estado
      FROM intervenciones i JOIN actuaciones_detalle d ON d.intervencion_id=i.id JOIN alumnado s ON s.id=i.alumno_id
      WHERE i.curso_id=? AND i.estado='abierta' AND d.revision IS NOT NULL
      UNION ALL
      SELECT m.revision,'','Revisión medida',m.id,m.alumno_id,COALESCE(s.cial,''),m.tipo,m.estado
      FROM medidas_demo m JOIN alumnado s ON s.id=m.alumno_id
      WHERE m.curso_id=? AND m.estado IN ('propuesta','en_aplicacion') AND m.revision IS NOT NULL
      ORDER BY 1,2,3,4""",(course,int(include_closed),course,course)).fetchall()
    rows.extend(neae_pending(db,course))
    rows.extend(protocolos_pending(db,course))
    rows.extend(asistencia_pending(db,course))
    rows.extend(vocacion_pending(db,course))
    rows.extend(tutoria_pending(db,course))
    return sorted((r for r in rows if not through or r[0]<=through),key=lambda r:(r[0],r[1],r[2],r[3]))
def inbox(db,course):
    return db.execute("""SELECT 'Solicitud',s.id,s.alumno_id,COALESCE(a.cial,''),s.fecha,s.origen||' | '||s.prioridad,s.estado
       FROM solicitudes s JOIN alumnado a ON a.id=s.alumno_id WHERE s.curso_id=? AND s.estado IN ('recibida','en_revision','en_intervencion')
       UNION ALL
       SELECT 'Informe',r.id,r.alumno_id,COALESCE(a.cial,''),r.fecha,r.codigo,r.estado
       FROM informes_demo r JOIN alumnado a ON a.id=r.alumno_id WHERE r.curso_id=? AND r.estado='borrador'
       UNION ALL
       SELECT 'Intervención',i.id,i.alumno_id,COALESCE(a.cial,''),i.fecha,i.categoria,i.estado
       FROM intervenciones i JOIN alumnado a ON a.id=i.alumno_id WHERE i.curso_id=? AND i.estado='abierta'
       ORDER BY 5,1,2""",(course,course,course)).fetchall()

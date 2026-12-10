"""Acción tutorial colectiva y coordinación institucional. Datos exclusivamente ficticios."""
from expediente import iso,clean
from solicitudes import active_enrolment
TABLES=("tutoria_demo","tutoria_eventos_demo","entidades_demo","coordinacion_demo")
KINDS=("Actividad de tutoría","Reunión de tutores","Orientación colectiva","Transición entre etapas")
ENTITIES=("EOEP","Servicios sociales","Servicios sanitarios","Otro centro educativo","Otro servicio público")
DDL=(
"""CREATE TABLE IF NOT EXISTS tutoria_demo (
id INTEGER PRIMARY KEY, curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
grupo_id INTEGER, fecha TEXT NOT NULL, tipo TEXT NOT NULL, titulo TEXT NOT NULL,
objetivo TEXT NOT NULL, responsable TEXT NOT NULL, recursos TEXT NOT NULL,
estado TEXT NOT NULL CHECK(estado IN ('prevista','realizada','cancelada')),
FOREIGN KEY(grupo_id,curso_id) REFERENCES grupos(id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS tutoria_eventos_demo (
id INTEGER PRIMARY KEY, actividad_id INTEGER NOT NULL REFERENCES tutoria_demo(id),
fecha TEXT NOT NULL, evento TEXT NOT NULL, nota TEXT NOT NULL, asistentes INTEGER,
CHECK(asistentes IS NULL OR asistentes>=0))""",
"""CREATE TABLE IF NOT EXISTS entidades_demo (
id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, nombre TEXT NOT NULL UNIQUE,
contacto TEXT NOT NULL, nota TEXT NOT NULL, activa INTEGER NOT NULL DEFAULT 1 CHECK(activa IN (0,1)))""",
"""CREATE TABLE IF NOT EXISTS coordinacion_demo (
id INTEGER PRIMARY KEY, curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
entidad_id INTEGER NOT NULL REFERENCES entidades_demo(id),
alumno_id INTEGER REFERENCES alumnado(id), matricula_id INTEGER,
fecha TEXT NOT NULL, finalidad TEXT NOT NULL, medio TEXT NOT NULL, acuerdos TEXT NOT NULL,
responsable TEXT NOT NULL, revision TEXT,
CHECK((alumno_id IS NULL AND matricula_id IS NULL) OR (alumno_id IS NOT NULL AND matricula_id IS NOT NULL)),
FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"CREATE INDEX IF NOT EXISTS tutoria_fecha ON tutoria_demo(curso_id,estado,fecha)",
"CREATE INDEX IF NOT EXISTS coordinacion_fecha ON coordinacion_demo(curso_id,fecha)"
)
def install(db):
    for sql in DDL: db.execute(sql)
def check_course(db,cid,day):
    iso(day)
    r=db.execute("SELECT inicio,fin,estado FROM cursos_academicos WHERE id=?",(cid,)).fetchone()
    if not r or r[2]!="activo" or not f"{r[0]}-09-01"<=day<=f"{r[1]}-08-31":
        raise ValueError("Fecha fuera del curso activo.")
def create_activity(db,cid,day,kind,title,goal,owner,resources="",group=None):
    if kind not in KINDS: raise ValueError("Tipo de actividad incorrecto.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        check_course(db,cid,day)
        if group is not None and not db.execute("SELECT 1 FROM grupos WHERE id=? AND curso_id=?",(group,cid)).fetchone():
            raise ValueError("Grupo de otro curso.")
        return db.execute("""INSERT INTO tutoria_demo(curso_id,grupo_id,fecha,tipo,titulo,objetivo,responsable,recursos,estado)
          VALUES (?,?,?,?,?,?,?,?,'prevista')""",(cid,group,day,kind,clean(title,180,True),clean(goal,2000,True),clean(owner,200,True),clean(resources,1000))).lastrowid
def activity(db,cid,i):
    row=db.execute("""SELECT id,grupo_id,fecha,tipo,titulo,objetivo,responsable,recursos,estado FROM tutoria_demo
      WHERE curso_id=? AND id=?""",(cid,i)).fetchone()
    if not row: raise ValueError("Actividad inexistente.")
    events=db.execute("SELECT fecha,evento,nota,asistentes FROM tutoria_eventos_demo WHERE actividad_id=? ORDER BY id",(i,)).fetchall()
    return row,events
def finish(db,cid,i,day,state,note,attendance=None):
    if state not in ("realizada","cancelada"): raise ValueError("Estado incorrecto.")
    if attendance is not None and (state!="realizada" or type(attendance) is not int or attendance<0):
        raise ValueError("Recuento de participantes incorrecto.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        check_course(db,cid,day)
        row,_=activity(db,cid,i)
        if row[8]!="prevista" or (state=="realizada" and day<row[2]):
            raise ValueError("Actividad cerrada o fecha de realización anterior a la prevista.")
        from datetime import date
        if day>date.today().isoformat(): raise ValueError("No registre una actuación futura como realizada o cancelada.")
        db.execute("UPDATE tutoria_demo SET estado=? WHERE id=?",(state,i))
        db.execute("INSERT INTO tutoria_eventos_demo(actividad_id,fecha,evento,nota,asistentes) VALUES (?,?,?,?,?)",
                   (i,day,state,clean(note,2000,True),attendance))
def activities(db,cid):
    return db.execute("""SELECT t.id,t.fecha,t.tipo,t.titulo,COALESCE(g.nombre,'Departamento'),t.estado
      FROM tutoria_demo t LEFT JOIN grupos g ON g.id=t.grupo_id WHERE t.curso_id=? ORDER BY t.fecha,t.id""",(cid,)).fetchall()
def add_entity(db,kind,name,contact="",note=""):
    if kind not in ENTITIES or not name.startswith("FICTICIO "): raise ValueError("Entidad ficticia obligatoria.")
    if contact and not contact.startswith("DEMO-"): raise ValueError("Contacto ficticio DEMO- obligatorio.")
    with db:
        return db.execute("INSERT INTO entidades_demo(tipo,nombre,contacto,nota) VALUES (?,?,?,?)",
          (kind,clean(name,180,True),clean(contact,200),clean(note,1000))).lastrowid
def entities(db):
    return db.execute("SELECT id,tipo,nombre,contacto,nota FROM entidades_demo WHERE activa=1 ORDER BY nombre").fetchall()
def coordinate(db,cid,day,eid,purpose,medium,agreements,owner,aid=None,review=""):
    if review and iso(review)<day: raise ValueError("Revisión anterior a la actuación.")
    from datetime import date
    if day>date.today().isoformat(): raise ValueError("Registre solo coordinaciones ya realizadas.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        check_course(db,cid,day)
        if not db.execute("SELECT 1 FROM entidades_demo WHERE id=? AND activa=1",(eid,)).fetchone(): raise ValueError("Entidad inexistente o inactiva.")
        mid=active_enrolment(db,aid,cid,day) if aid is not None else None
        return db.execute("""INSERT INTO coordinacion_demo(curso_id,entidad_id,alumno_id,matricula_id,fecha,finalidad,medio,acuerdos,responsable,revision)
          VALUES (?,?,?,?,?,?,?,?,?,?)""",(cid,eid,aid,mid,day,clean(purpose,1000,True),clean(medium,120,True),clean(agreements,2000,True),clean(owner,200,True),review or None)).lastrowid
def coordinations(db,cid):
    return db.execute("""SELECT c.id,c.fecha,e.nombre,CASE WHEN c.alumno_id IS NULL THEN 'Institucional' ELSE 'Individual reservado' END,COALESCE(c.revision,'')
      FROM coordinacion_demo c JOIN entidades_demo e ON e.id=c.entidad_id WHERE c.curso_id=? ORDER BY c.fecha DESC,c.id DESC""",(cid,)).fetchall()
def coordination(db,cid,i):
    row=db.execute("""SELECT c.fecha,e.nombre,c.alumno_id,c.finalidad,c.medio,c.acuerdos,c.responsable,c.revision
      FROM coordinacion_demo c JOIN entidades_demo e ON e.id=c.entidad_id WHERE c.curso_id=? AND c.id=?""",(cid,i)).fetchone()
    if not row: raise ValueError("Coordinación inexistente.")
    return row
def complete_review(db,cid,i,day,note):
    with db:
        db.execute("BEGIN IMMEDIATE")
        check_course(db,cid,day)
        row=coordination(db,cid,i)
        if not row[7] or day<row[0]: raise ValueError("No hay revisión pendiente o fecha incorrecta.")
        # No borrar el registro previo: añadir coordinación sucesora sin revisión.
        from datetime import date
        if day>date.today().isoformat(): raise ValueError("Revisión futura.")
        e,aid,mid=db.execute("SELECT entidad_id,alumno_id,matricula_id FROM coordinacion_demo WHERE id=?",(i,)).fetchone()
        if aid is not None: mid=active_enrolment(db,aid,cid,day)
        db.execute("""INSERT INTO coordinacion_demo(curso_id,entidad_id,alumno_id,matricula_id,fecha,finalidad,medio,acuerdos,responsable,revision)
         VALUES (?,?,?,?,?,?,?,?,?,NULL)""",(cid,e,aid,mid,day,"Revisión del registro "+str(i),"Seguimiento",clean(note,2000,True),row[6]))
        db.execute("UPDATE coordinacion_demo SET revision=NULL WHERE id=?",(i,))
def pending(db,cid):
    rows=db.execute("""SELECT fecha,'','Acción tutorial',id,NULL,'',titulo,estado FROM tutoria_demo
      WHERE curso_id=? AND estado='prevista'""",(cid,)).fetchall()
    rows+=db.execute("""SELECT revision,'','Revisión coordinación',id,NULL,'','Consultar coordinación reservada','pendiente'
      FROM coordinacion_demo WHERE curso_id=? AND revision IS NOT NULL""",(cid,)).fetchall()
    return rows

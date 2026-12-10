"""Expediente de orientación: módulo de demostración, solo datos ficticios."""
from datetime import date

KINDS=("Entrevista alumnado","Entrevista familia","Entrevista profesorado","Valoración inicial","Asesoramiento docente","Medida educativa","Orientación académica","Orientación profesional","Apoyo FEOE","Seguimiento")
NEW_TABLES=("actuaciones_detalle","seguimientos")
DDL=(
"""CREATE TABLE IF NOT EXISTS actuaciones_detalle (
 id INTEGER PRIMARY KEY,
 intervencion_id INTEGER NOT NULL UNIQUE REFERENCES intervenciones(id),
 objetivo TEXT NOT NULL CHECK(length(objetivo) BETWEEN 1 AND 500),
 resumen TEXT NOT NULL CHECK(length(resumen)<=4000),
 acuerdos TEXT NOT NULL CHECK(length(acuerdos)<=4000),
 revision TEXT CHECK(revision IS NULL OR (date(revision,'+0 days') IS NOT NULL AND date(revision,'+0 days')=revision))
)""",
"""CREATE TABLE IF NOT EXISTS seguimientos (
 id INTEGER PRIMARY KEY,
 intervencion_id INTEGER NOT NULL REFERENCES intervenciones(id),
 fecha TEXT NOT NULL CHECK(date(fecha,'+0 days') IS NOT NULL AND date(fecha,'+0 days')=fecha),
 nota TEXT NOT NULL CHECK(length(nota) BETWEEN 1 AND 4000)
)""",
"CREATE INDEX IF NOT EXISTS seguimiento_intervencion ON seguimientos(intervencion_id,fecha)"
)
def install(db):
    for sql in DDL:
        db.execute(sql)

def iso(value):
    if date.fromisoformat(value).isoformat()!=value:
        raise ValueError("Fecha requerida: AAAA-MM-DD.")
    return value

def clean(value,limit,required=False):
    value=value.strip()
    if len(value)>limit or (required and not value):
        raise ValueError("Campo vacío o demasiado largo.")
    return value

def search(db,query="",course=None):
    query=query.strip().casefold()
    rows=db.execute("""SELECT a.id,a.cial,a.nombre,a.apellidos FROM alumnado a
       WHERE (? IS NULL OR EXISTS (SELECT 1 FROM matriculas m WHERE m.alumno_id=a.id AND m.curso_id=?)
           OR EXISTS (SELECT 1 FROM intervenciones i WHERE i.alumno_id=a.id AND i.curso_id=?))
       ORDER BY a.apellidos,a.nombre""",(course,course,course)).fetchall()
    return [r for r in rows if query in " ".join(str(v or "") for v in r[1:]).casefold()]

def courses_for(db,aid):
    return db.execute("""SELECT DISTINCT c.id,c.inicio,c.fin,c.estado FROM cursos_academicos c
      WHERE EXISTS (SELECT 1 FROM matriculas m WHERE m.curso_id=c.id AND m.alumno_id=?)
         OR EXISTS (SELECT 1 FROM intervenciones i WHERE i.curso_id=c.id AND i.alumno_id=?)
      ORDER BY c.inicio DESC""",(aid,aid)).fetchall()

def timeline(db,aid,course=None):
    return db.execute("""SELECT i.id,c.inicio||'-'||c.fin,i.fecha,i.categoria,i.estado,
       COALESCE(d.objetivo,''),COALESCE(d.revision,'')
       FROM intervenciones i JOIN cursos_academicos c ON c.id=i.curso_id
       LEFT JOIN actuaciones_detalle d ON d.intervencion_id=i.id
       WHERE i.alumno_id=? AND (? IS NULL OR i.curso_id=?)
       ORDER BY i.fecha DESC,i.id DESC""",(aid,course,course)).fetchall()

def new_action(db,aid,course,day,kind,goal,summary="",agreements="",review=""):
    iso(day)
    if review and iso(review)<day:
        raise ValueError("La revisión no puede ser anterior a la actuación.")
    if kind not in KINDS:
        raise ValueError("Tipo de actuación no reconocido.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT inicio,estado FROM cursos_academicos WHERE id=?",(course,)).fetchone()
        if not row or row[1]!="activo" or not date(row[0],9,1)<=date.fromisoformat(day)<=date(row[0]+1,8,31):
            raise ValueError("Actuación fuera del curso activo.")
        matches=db.execute("""SELECT id FROM matriculas WHERE alumno_id=? AND curso_id=?
            AND fecha_alta<=? AND (fecha_baja IS NULL OR fecha_baja>=?)""",(aid,course,day,day)).fetchall()
        if len(matches)!=1:
            raise ValueError("Debe existir una única matrícula aplicable a esa fecha.")
        iid=db.execute("""INSERT INTO intervenciones(alumno_id,curso_id,matricula_id,fecha,categoria,estado)
            VALUES (?,?,?,?,?,'abierta')""",(aid,course,matches[0][0],day,kind)).lastrowid
        db.execute("INSERT INTO actuaciones_detalle(intervencion_id,objetivo,resumen,acuerdos,revision) VALUES (?,?,?,?,?)",
            (iid,clean(goal,500,True),clean(summary,4000),clean(agreements,4000),review or None))
        return iid

def detail(db,aid,iid):
    row=db.execute("""SELECT i.fecha,i.categoria,i.estado,d.objetivo,d.resumen,d.acuerdos,d.revision
       FROM intervenciones i LEFT JOIN actuaciones_detalle d ON d.intervencion_id=i.id
       WHERE i.id=? AND i.alumno_id=?""",(iid,aid)).fetchone()
    if not row:
        raise ValueError("Actuación no encontrada.")
    notes=db.execute("SELECT fecha,nota FROM seguimientos WHERE intervencion_id=? ORDER BY fecha,id",(iid,)).fetchall()
    return row,notes

def follow_up(db,aid,iid,day,note,close=False,next_review=None):
    iso(day)
    if next_review and (close or iso(next_review)<day):
        raise ValueError('Próxima revisión incompatible.')
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("""SELECT i.fecha,i.estado,c.inicio,c.estado
            FROM intervenciones i JOIN cursos_academicos c ON c.id=i.curso_id
            WHERE i.id=? AND i.alumno_id=?""",(iid,aid)).fetchone()
        if not row or row[1]=="cerrada" or row[3]!="activo":
            raise ValueError("La actuación no está disponible para seguimiento en el curso activo.")
        last=db.execute("SELECT max(fecha) FROM seguimientos WHERE intervencion_id=?",(iid,)).fetchone()[0]
        if day<max(row[0],last or row[0]) or date.fromisoformat(day)>date(row[2]+1,8,31):
            raise ValueError("Fecha de seguimiento incompatible.")
        if next_review is not None and not close:
            if not db.execute("SELECT 1 FROM actuaciones_detalle WHERE intervencion_id=?",(iid,)).fetchone():
                raise ValueError("La actuación antigua no dispone de ficha de detalle.")
            if next_review and date.fromisoformat(next_review)>date(row[2]+1,8,31):
                raise ValueError("Próxima revisión fuera del curso.")
            db.execute("UPDATE actuaciones_detalle SET revision=? WHERE intervencion_id=?",(next_review or None,iid))
        db.execute("INSERT INTO seguimientos(intervencion_id,fecha,nota) VALUES (?,?,?)",(iid,day,clean(note,4000,True)))
        db.execute("UPDATE intervenciones SET estado=? WHERE id=?",("cerrada" if close else "abierta",iid))

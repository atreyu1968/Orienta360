"""Operaciones académicas de demostración. Sin persistencia ni datos reales."""
from datetime import date, timedelta

def clean(value, maxlen=120):
    value=" ".join(value.split())
    if not value or len(value)>maxlen:
        raise ValueError("Texto vacío o demasiado largo.")
    return value

def years(db):
    return db.execute("SELECT id,inicio,fin,estado FROM cursos_academicos ORDER BY inicio").fetchall()

def teachings(db):
    return db.execute("SELECT id,etapa,codigo,nombre,familia_profesional FROM ensenanzas ORDER BY etapa,nombre").fetchall()

def create_year(db, year, copy_from=None):
    if not isinstance(year,int) or not 1900<=year<=2200:
        raise ValueError("Año de inicio incorrecto.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if copy_from is not None and not db.execute("SELECT 1 FROM cursos_academicos WHERE id=?",(copy_from,)).fetchone():
            raise ValueError("Curso de origen inexistente.")
        uid=db.execute("INSERT INTO cursos_academicos(inicio,fin) VALUES (?,?)",(year,year+1)).lastrowid
        if copy_from is not None:
            db.execute("""INSERT INTO grupos(curso_id,ensenanza_id,nivel,nombre,turno,programa,modalidad)
                SELECT ?,ensenanza_id,nivel,nombre,turno,programa,modalidad FROM grupos WHERE curso_id=?""",(uid,copy_from))
        return uid

def activate_year(db, uid):
    """Cierra administrativamente el anterior sin borrar ni cambiar matrículas."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        target=db.execute("SELECT inicio,estado FROM cursos_academicos WHERE id=?",(uid,)).fetchone()
        if not target or target[1]=="cerrado":
            raise ValueError("Seleccione un curso planificado o activo.")
        active=db.execute("SELECT id,inicio FROM cursos_academicos WHERE estado='activo'").fetchone()
        if active and active[0]==uid:
            return
        if active and active[1]>=target[0]:
            raise ValueError("No se puede retroceder a un curso anterior.")
        if active:
            db.execute("UPDATE cursos_academicos SET estado='cerrado' WHERE id=?",(active[0],))
        db.execute("UPDATE cursos_academicos SET estado='activo' WHERE id=?",(uid,))

def create_teaching(db, stage, code, name, family=""):
    with db:
        return db.execute("INSERT INTO ensenanzas(etapa,codigo,nombre,familia_profesional) VALUES (?,?,?,?)",
                          (stage,clean(code,30).upper(),clean(name),clean(family) if family.strip() else None)).lastrowid

def save_group(db, course, teaching, level, name, shift, program="", mode="", group_id=None):
    with db:
        db.execute("BEGIN IMMEDIATE")
        year=db.execute("SELECT estado FROM cursos_academicos WHERE id=?",(course,)).fetchone()
        if not year or year[0]=="cerrado":
            raise ValueError("Curso cerrado o inexistente.")
        if not isinstance(level,int) or not 1<=level<=10:
            raise ValueError("Nivel incorrecto.")
        values=(course,teaching,level,clean(name,40),shift,clean(program) if program.strip() else "",clean(mode) if mode.strip() else "")
        if group_id is None:
            return db.execute("INSERT INTO grupos(curso_id,ensenanza_id,nivel,nombre,turno,programa,modalidad) VALUES (?,?,?,?,?,?,?)",values).lastrowid
        old=db.execute("SELECT curso_id FROM grupos WHERE id=?",(group_id,)).fetchone()
        if not old or old[0]!=course:
            raise ValueError("No se puede mover un grupo entre cursos.")
        if db.execute("SELECT 1 FROM matriculas WHERE grupo_id=? LIMIT 1",(group_id,)).fetchone():
            raise ValueError("Grupo con historial: cree otro grupo y traslade las matrículas.")
        db.execute("UPDATE grupos SET curso_id=?,ensenanza_id=?,nivel=?,nombre=?,turno=?,programa=?,modalidad=? WHERE id=?",(*values,group_id))
        return group_id

def transfer(db, aid, origin, destination, effective):
    day=date.fromisoformat(effective)
    if day.isoformat()!=effective or origin==destination:
        raise ValueError("Fecha o destino incorrecto.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("""SELECT m.id,m.curso_id,m.fecha_alta,c.inicio,c.estado
            FROM matriculas m JOIN cursos_academicos c ON c.id=m.curso_id
            WHERE m.alumno_id=? AND m.grupo_id=? AND m.fecha_baja IS NULL""",(aid,origin)).fetchone()
        target=db.execute("SELECT curso_id FROM grupos WHERE id=?",(destination,)).fetchone()
        if not row or not target or target[0]!=row[1] or row[4]=="cerrado":
            raise ValueError("Matrícula de origen o destino incompatible.")
        if not date.fromisoformat(row[2])<day<=date(row[3]+1,8,31):
            raise ValueError("Fecha fuera del periodo o no posterior al alta.")
        if db.execute("SELECT 1 FROM matriculas WHERE alumno_id=? AND grupo_id=? AND (fecha_baja IS NULL OR fecha_baja>=?)",(aid,destination,effective)).fetchone():
            raise ValueError("El destino ya tiene una matrícula coincidente.")
        db.execute("UPDATE matriculas SET fecha_baja=? WHERE id=?",((day-timedelta(days=1)).isoformat(),row[0]))
        return db.execute("INSERT INTO matriculas(alumno_id,curso_id,grupo_id,fecha_alta) VALUES (?,?,?,?)",(aid,row[1],destination,effective)).lastrowid

"""Organización de grupos y matrículas DEMO.
Un grupo principal por alumno y curso; traslados conservados.
Operaciones administrativas locales, nunca expuestas a terminales.
"""
import re

def _lock_course(conn,course_id):
    row=conn.execute("SELECT estado FROM orienta.cursos_academicos WHERE id=%s FOR SHARE",(course_id,)).fetchone()
    if not row or row[0]=="cerrado":
        raise ValueError("Curso inexistente o cerrado")
    return row[0]

def list_groups(conn,course_id):
    return conn.execute("""SELECT g.id,g.ensenanza,g.nivel,g.codigo,count(m.alumno_id)
        FROM orienta.grupos g LEFT JOIN orienta.matriculas m ON m.grupo_id=g.id
        WHERE g.curso_id=%s GROUP BY g.id ORDER BY g.ensenanza,g.nivel,g.codigo""",(course_id,)).fetchall()

def create_group(conn,course_id,teaching,level,code):
    if teaching not in ("ESO","BACH","FPB","CFGM","CFGS","OTRAS"):
        raise ValueError("Enseñanza no válida")
    if not isinstance(level,str) or not 1<=len(level.strip())<=60 or any(ord(c)<32 for c in level):
        raise ValueError("Nivel no válido")
    if not isinstance(code,str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{0,19}",code):
        raise ValueError("Código de grupo no válido")
    with conn.transaction():
        _lock_course(conn,course_id)
        return conn.execute("""INSERT INTO orienta.grupos(curso_id,ensenanza,nivel,codigo)
            VALUES (%s,%s,%s,%s) RETURNING id""",(course_id,teaching,level.strip(),code)).fetchone()[0]

def assign_group(conn,student_id,course_id,group_id):
    """Alta o traslado. Serializar las operaciones del mismo alumno."""
    with conn.transaction():
        if _lock_course(conn,course_id)!="activo":
            raise ValueError("Solo se matricula en un curso activo")
        student=conn.execute("SELECT id FROM orienta.alumnado WHERE id=%s FOR UPDATE",(student_id,)).fetchone()
        if not student:
            raise ValueError("Alumno no disponible")
        if not conn.execute("SELECT id FROM orienta.grupos WHERE id=%s AND curso_id=%s",(group_id,course_id)).fetchone():
            raise ValueError("El grupo no pertenece al curso")
        row=conn.execute("SELECT grupo_id FROM orienta.matriculas WHERE alumno_id=%s AND curso_id=%s",(student_id,course_id)).fetchone()
        previous=row[0] if row else None
        if previous==group_id:
            return False
        conn.execute("""INSERT INTO orienta.matriculas(alumno_id,curso_id,grupo_id)
            VALUES (%s,%s,%s) ON CONFLICT(alumno_id,curso_id)
            DO UPDATE SET grupo_id=excluded.grupo_id""",(student_id,course_id,group_id))
        conn.execute("""INSERT INTO orienta.movimientos_matricula(alumno_id,curso_id,grupo_anterior,grupo_nuevo)
            VALUES (%s,%s,%s,%s)""",(student_id,course_id,previous,group_id))
        return True

def student_enrollments(conn,student_id):
    return conn.execute("""SELECT c.inicio,c.fin,c.estado,g.ensenanza,g.nivel,g.codigo
        FROM orienta.matriculas m JOIN orienta.cursos_academicos c ON c.id=m.curso_id
        JOIN orienta.grupos g ON g.id=m.grupo_id
        WHERE m.alumno_id=%s ORDER BY c.inicio DESC""",(student_id,)).fetchall()

def group_students(conn,course_id,group_id):
    return conn.execute("""SELECT a.id,a.cial,a.nombre FROM orienta.matriculas m
        JOIN orienta.alumnado a ON a.id=m.alumno_id
        WHERE m.curso_id=%s AND m.grupo_id=%s ORDER BY a.cial,a.id""",(course_id,group_id)).fetchall()

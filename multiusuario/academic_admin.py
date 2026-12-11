"""Gestión administrativa local de cursos y alumnado sintético.
No se admiten nombres ni CIAL reales en esta versión.
"""
import re

def list_courses(conn):
    return conn.execute("""SELECT id,inicio,fin,estado
        FROM orienta.cursos_academicos ORDER BY inicio DESC""").fetchall()

def create_course(conn,year):
    if type(year) is not int or not 1900<=year<=2200:
        raise ValueError("Año de inicio no válido")
    with conn.transaction():
        return conn.execute("""INSERT INTO orienta.cursos_academicos(inicio)
            VALUES (%s) RETURNING id""",(year,)).fetchone()[0]

def activate_course(conn,course_id):
    """No cerrar automáticamente un curso ni reabrir cursos cerrados."""
    with conn.transaction():
        conn.execute("LOCK TABLE orienta.cursos_academicos IN SHARE ROW EXCLUSIVE MODE")
        row=conn.execute("SELECT estado FROM orienta.cursos_academicos WHERE id=%s",(course_id,)).fetchone()
        if not row or row[0]=="cerrado":
            raise ValueError("Curso no disponible")
        if row[0]=="activo":
            return False
        if conn.execute("SELECT 1 FROM orienta.cursos_academicos WHERE estado='activo'").fetchone():
            raise ValueError("Cierre primero el curso activo")
        conn.execute("UPDATE orienta.cursos_academicos SET estado='activo' WHERE id=%s",(course_id,))
        return True

def close_course(conn,course_id):
    with conn.transaction():
        conn.execute("LOCK TABLE orienta.cursos_academicos IN SHARE ROW EXCLUSIVE MODE")
        row=conn.execute("UPDATE orienta.cursos_academicos SET estado='cerrado' WHERE id=%s AND estado='activo' RETURNING id",(course_id,)).fetchone()
        return row is not None

def create_student(conn,cial):
    if not isinstance(cial,str) or not re.fullmatch(r"Z00Z[0-9]{5}[A-Z]",cial):
        raise ValueError("Solo se admiten CIAL sintéticos Z00Z00000A")
    # El nombre se deriva del código ficticio; no se solicita ningún dato personal.
    with conn.transaction():
        return conn.execute("""INSERT INTO orienta.alumnado(cial,nombre,apellidos)
            VALUES (%s,%s,'PRUEBA') RETURNING id""",(cial,"FICTICIO "+cial)).fetchone()[0]

def student_history(conn,student_id):
    return conn.execute("""SELECT i.id,c.inicio,c.fin,i.titulo,i.estado,i.revision
        FROM orienta.informes i JOIN orienta.cursos_academicos c ON c.id=i.curso_id
        WHERE i.alumno_id=%s ORDER BY c.inicio DESC,i.id""",(student_id,)).fetchall()

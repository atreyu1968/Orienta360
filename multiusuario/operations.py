"""Operaciones centrales de demostración. Conexión psycopg exclusiva del servicio.
Cada llamada requiere una conexión dedicada y sin transacción previa.
No exponer este módulo ni credenciales PostgreSQL a terminales.
"""
import hashlib
import secrets

class Conflict(Exception):
    pass

def token_hash(token):
    return hashlib.sha256(token.encode("ascii")).digest()

def start_session(conn, user_id, terminal_id):
    """Solo invocar DESPUÉS de verificar contraseña e identidad del terminal.
    El servicio de autenticación todavía no está implementado.
    """
    token = secrets.token_urlsafe(32)
    with conn.transaction():
        row = conn.execute("""SELECT u.id FROM orienta.usuarios u
            CROSS JOIN orienta.terminales t
            WHERE u.id=%s AND u.activo AND t.id=%s AND t.autorizado
            FOR SHARE OF u,t""", (user_id, terminal_id)).fetchone()
        if not row:
            raise PermissionError("Acceso denegado")
        conn.execute("""INSERT INTO orienta.sesiones
            (token_hash,usuario_id,terminal_id,expira)
            VALUES (%s,%s,%s,now()+interval '8 hours')""",
            (token_hash(token),user_id,terminal_id))
    return token

def authorize(conn, token, terminal_id):
    row = conn.execute("""SELECT s.usuario_id,u.rol
        FROM orienta.sesiones s
        JOIN orienta.usuarios u ON u.id=s.usuario_id
        JOIN orienta.terminales t ON t.id=s.terminal_id
        WHERE s.token_hash=%s AND s.terminal_id=%s AND s.revocada IS NULL
          AND s.expira>now() AND s.actividad>now()-interval '5 minutes'
          AND u.activo AND t.autorizado
        FOR UPDATE OF s FOR SHARE OF u,t""",
        (token_hash(token),terminal_id)).fetchone()
    if not row:
        raise PermissionError("Sesión no válida")
    conn.execute("UPDATE orienta.sesiones SET actividad=now() WHERE token_hash=%s",(token_hash(token),))
    return row

def read_report(conn, token, terminal_id, report_id):
    with conn.transaction():
        user, role = authorize(conn,token,terminal_id)
        if role != "orientador":
            raise PermissionError("Acceso denegado")
        row = conn.execute("""SELECT i.id,i.titulo,i.contenido,i.revision,i.estado
            FROM orienta.informes i JOIN orienta.acceso_expediente a
            ON a.alumno_id=i.alumno_id
            WHERE i.id=%s AND a.usuario_id=%s FOR SHARE OF a""",
            (report_id,user)).fetchone()
        if not row:
            raise PermissionError("Acceso denegado")
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,accion,informe_id)
            VALUES (%s,%s,'CONSULTA',%s)""",(user,terminal_id,report_id))
        return row

def update_report(conn, token, terminal_id, report_id, expected_revision, content):
    from psycopg.types.json import Jsonb
    with conn.transaction():
        user, role = authorize(conn,token,terminal_id)
        if role != "orientador":
            raise PermissionError("Acceso denegado")
        permitted = conn.execute("""SELECT a.editar,c.estado FROM orienta.acceso_expediente a
            JOIN orienta.informes i ON i.alumno_id=a.alumno_id
            JOIN orienta.cursos_academicos c ON c.id=i.curso_id
            WHERE i.id=%s AND a.usuario_id=%s FOR SHARE OF a,c""",
            (report_id,user)).fetchone()
        if not permitted or not permitted[0]:
            raise PermissionError("Acceso denegado")
        if permitted[1]=="cerrado":
            raise Conflict("El curso académico está cerrado; el informe es de solo lectura")
        row = conn.execute("""UPDATE orienta.informes
            SET contenido=%s,revision=revision+1,modificado=now()
            WHERE id=%s AND revision=%s AND estado='borrador'
            RETURNING revision""",(Jsonb(content),report_id,expected_revision)).fetchone()
        if not row:
            raise Conflict("El informe cambió o no es editable; recargue antes de guardar")
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,accion,informe_id)
            VALUES (%s,%s,'EDICION',%s)""",(user,terminal_id,report_id))
        return row[0]

def end_session(conn, token, terminal_id):
    with conn.transaction():
        conn.execute("""UPDATE orienta.sesiones SET revocada=now()
            WHERE token_hash=%s AND terminal_id=%s AND revocada IS NULL""",
            (token_hash(token),terminal_id))

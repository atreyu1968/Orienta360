"""Administración local DEMO de usuarios y expedientes.
Solo propietario local. No exponer mediante API remota.
"""
import re
import secrets
from auth import password_digest

def list_users(conn):
    return conn.execute("SELECT id,login,rol,activo FROM orienta.usuarios ORDER BY login").fetchall()

def create_user(conn,login,role="orientador"):
    if not isinstance(login,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,39}",login):
        raise ValueError("Identificador de usuario no válido")
    if role!="orientador":
        raise ValueError("Solo altas de orientadores desde esta herramienta")
    password=secrets.token_urlsafe(24)
    digest=password_digest(password)
    with conn.transaction():
        uid=conn.execute("INSERT INTO orienta.usuarios(login,rol,digest) VALUES (%s,%s,%s) RETURNING id",(login,role,digest)).fetchone()[0]
        conn.execute("INSERT INTO orienta.auditoria(usuario_id,accion) VALUES (%s,'ALTA_USUARIO_LOCAL')",(uid,))
    return uid,password

def disable_user(conn,uid):
    with conn.transaction():
        row=conn.execute("UPDATE orienta.usuarios SET activo=false WHERE id=%s AND rol='orientador' AND activo RETURNING id",(uid,)).fetchone()
        if not row:
            return False
        conn.execute("INSERT INTO orienta.auditoria(usuario_id,accion) VALUES (%s,'BAJA_USUARIO_LOCAL')",(uid,))
        return True

def reset_password(conn,uid):
    """Generar nueva clave y revocar todas las sesiones en una transacción.
    login() bloquea el usuario antes de emitir una sesión; por tanto un
    inicio concurrente con la clave anterior no sobrevive al cambio.
    Una colisión de bloqueos aborta la transacción completa, sin cambio parcial.
    """
    password=secrets.token_urlsafe(24)
    digest=password_digest(password)
    with conn.transaction():
        row=conn.execute("""UPDATE orienta.usuarios SET digest=%s
            WHERE id=%s AND rol='orientador' AND activo RETURNING id""",(digest,uid)).fetchone()
        if not row:
            raise PermissionError("Orientador no disponible")
        conn.execute("""UPDATE orienta.sesiones SET revocada=now()
            WHERE usuario_id=%s AND revocada IS NULL""",(uid,))
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,accion)
            VALUES (%s,'RESTABLECIMIENTO_CLAVE_LOCAL')""",(uid,))
    return password

def list_students(conn):
    return conn.execute("SELECT id,cial,nombre,apellidos FROM orienta.alumnado ORDER BY id").fetchall()

def list_access(conn,uid):
    return conn.execute("""SELECT a.alumno_id,p.cial,p.nombre,a.editar
      FROM orienta.acceso_expediente a JOIN orienta.alumnado p ON p.id=a.alumno_id
      WHERE a.usuario_id=%s ORDER BY a.alumno_id""",(uid,)).fetchall()

def set_access(conn,uid,student_id,mode):
    if mode not in ("lectura","edicion","ninguno"):
        raise ValueError("Permiso inválido")
    with conn.transaction():
        user=conn.execute("SELECT id FROM orienta.usuarios WHERE id=%s AND rol='orientador' AND activo FOR SHARE",(uid,)).fetchone()
        if not user:
            raise PermissionError("Orientador no disponible")
        if not conn.execute("SELECT id FROM orienta.alumnado WHERE id=%s FOR SHARE",(student_id,)).fetchone():
            raise ValueError("Expediente no disponible")
        if mode=="ninguno":
            conn.execute("DELETE FROM orienta.acceso_expediente WHERE usuario_id=%s AND alumno_id=%s",(uid,student_id))
        else:
            conn.execute("""INSERT INTO orienta.acceso_expediente(usuario_id,alumno_id,editar)
              VALUES (%s,%s,%s) ON CONFLICT(usuario_id,alumno_id)
              DO UPDATE SET editar=excluded.editar""",(uid,student_id,mode=="edicion"))
        conn.execute("INSERT INTO orienta.auditoria(usuario_id,alumno_id,accion) VALUES (%s,%s,%s)",(uid,student_id,"PERMISO_"+mode.upper()+"_LOCAL"))

def preview_group_access(conn,uid,course_id,group_id,mode):
    """Instantánea explícita: permisos individuales, no una regla dinámica."""
    if mode not in ("lectura","edicion"):
        raise ValueError("Solo se permite conceder acceso en bloque")
    with conn.transaction():
        if not conn.execute("SELECT id FROM orienta.usuarios WHERE id=%s AND rol='orientador' AND activo FOR SHARE",(uid,)).fetchone():
            raise PermissionError("Orientador no disponible")
        if not conn.execute("""SELECT g.id FROM orienta.grupos g JOIN orienta.cursos_academicos c
            ON c.id=g.curso_id WHERE g.id=%s AND c.id=%s AND c.estado='activo' FOR SHARE OF c""",(group_id,course_id)).fetchone():
            raise ValueError("Grupo o curso no disponible")
        rows=conn.execute("""SELECT m.alumno_id,a.editar FROM orienta.matriculas m
            LEFT JOIN orienta.acceso_expediente a ON a.alumno_id=m.alumno_id AND a.usuario_id=%s
            WHERE m.curso_id=%s AND m.grupo_id=%s ORDER BY m.alumno_id""",(uid,course_id,group_id)).fetchall()
        return {"ids":tuple(r[0] for r in rows),"nuevos":sum(r[1] is None for r in rows),
                "ampliados":sum(r[1] is False and mode=="edicion" for r in rows),
                "conservados":sum(r[1] is True or (r[1] is False and mode=="lectura") for r in rows)}

def grant_group_access(conn,uid,course_id,group_id,mode,expected_ids):
    """Conceder a la lista revisada. No reducir permisos preexistentes.
    Los traslados posteriores exigen revisión administrativa explícita.
    """
    with conn.transaction():
        snapshot=preview_group_access(conn,uid,course_id,group_id,mode)
        # Bloquea altas y traslados concurrentes durante la confirmación,
        # incluidas nuevas filas que no pueden bloquearse con FOR SHARE.
        conn.execute("LOCK TABLE orienta.matriculas IN SHARE MODE")
        rows=conn.execute("""SELECT alumno_id FROM orienta.matriculas WHERE curso_id=%s AND grupo_id=%s
             ORDER BY alumno_id FOR SHARE""",(course_id,group_id)).fetchall()
        ids=tuple(r[0] for r in rows)
        if not ids or ids!=tuple(expected_ids) or ids!=snapshot["ids"]:
            raise ValueError("El grupo ha cambiado o está vacío; revise nuevamente")
        changed=conn.execute("""WITH changed AS (
            INSERT INTO orienta.acceso_expediente AS existing(usuario_id,alumno_id,editar)
            SELECT %s,id,%s FROM unnest(%s::bigint[]) AS ids(id)
            ON CONFLICT(usuario_id,alumno_id) DO UPDATE SET editar=excluded.editar
            WHERE NOT existing.editar AND excluded.editar
            RETURNING alumno_id)
            INSERT INTO orienta.auditoria(usuario_id,alumno_id,grupo_id,accion)
            SELECT %s,alumno_id,%s,%s FROM changed RETURNING alumno_id""",
            (uid,mode=="edicion",list(ids),uid,group_id,"PERMISO_GRUPO_"+mode.upper()+"_LOCAL")).fetchall()
        return len(changed)

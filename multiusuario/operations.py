"""Operaciones centrales de demostración. Conexión psycopg exclusiva del servicio.
Cada llamada requiere una conexión dedicada y sin transacción previa.
No exponer este módulo ni credenciales PostgreSQL a terminales.
"""
import hashlib
import secrets
from structured_reports import TITLES, BY_TITLE, validate_payload, AUX_TEMPLATES, PREVIOUS_REQUIRED, PREVIOUS_TYPES, eligible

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

def read_report(conn, token, terminal_id, report_id, include_context=False):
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
        if include_context:
            snapshot=conn.execute("SELECT datos FROM orienta.informe_contexto WHERE informe_id=%s",(report_id,)).fetchone()
            return (*row,snapshot[0] if snapshot else None)
        return row

def update_report(conn, token, terminal_id, report_id, expected_revision, content):
    from psycopg.types.json import Jsonb
    with conn.transaction():
        user, role = authorize(conn,token,terminal_id)
        if role != "orientador":
            raise PermissionError("Acceso denegado")
        permitted = conn.execute("""SELECT a.editar,c.estado,i.titulo FROM orienta.acceso_expediente a
            JOIN orienta.informes i ON i.alumno_id=a.alumno_id
            JOIN orienta.cursos_academicos c ON c.id=i.curso_id
            WHERE i.id=%s AND a.usuario_id=%s FOR SHARE OF a,c""",
            (report_id,user)).fetchone()
        if not permitted or not permitted[0]:
            raise PermissionError("Acceso denegado")
        if permitted[1]=="cerrado":
            raise Conflict("El curso académico está cerrado; el informe es de solo lectura")
        validate_payload(permitted[2],content)
        conn.execute("SELECT set_config('orienta.editor_id',%s,true),set_config('orienta.terminal_id',%s,true)",(str(user),str(terminal_id)))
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

PAGE_SIZE=100

def _cursor(value):
    if type(value) is not int or not 0<=value<=9223372036854775807:
        raise ValueError("Cursor incorrecto")
    return value

def list_expedients(conn,token,terminal_id,after=0):
    after=_cursor(after)
    with conn.transaction():
        user,role=authorize(conn,token,terminal_id)
        if role!="orientador":
            raise PermissionError("Acceso denegado")
        rows=conn.execute("""SELECT p.id,p.cial,p.nombre,p.apellidos,a.editar
            FROM orienta.acceso_expediente a JOIN orienta.alumnado p ON p.id=a.alumno_id
            WHERE a.usuario_id=%s AND p.id>%s ORDER BY p.id LIMIT %s FOR SHARE OF a""",
            (user,after,PAGE_SIZE+1)).fetchall()
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,accion)
            VALUES (%s,%s,'LISTADO_EXPEDIENTES')""",(user,terminal_id))
        return {"items":[dict(zip(("id","cial","nombre","apellidos","editar"),row)) for row in rows[:PAGE_SIZE]],
                "next":rows[PAGE_SIZE-1][0] if len(rows)>PAGE_SIZE else None}

def list_reports(conn,token,terminal_id,student_id,after=0):
    after=_cursor(after)
    if _cursor(student_id)==0:
        raise ValueError("Expediente no válido")
    with conn.transaction():
        user,role=authorize(conn,token,terminal_id)
        if role!="orientador":
            raise PermissionError("Acceso denegado")
        access=conn.execute("""SELECT editar FROM orienta.acceso_expediente
            WHERE alumno_id=%s AND usuario_id=%s FOR SHARE""",(student_id,user)).fetchone()
        if access is None:
            raise PermissionError("Acceso denegado")
        rows=conn.execute("""SELECT i.id,i.titulo,i.estado,i.revision,c.inicio,c.fin,
            (%s AND i.estado='borrador' AND c.estado<>'cerrado') AS editable,
            (i.autor_id=%s AND %s AND i.estado='borrador' AND c.estado='activo') AS validable
            FROM orienta.informes i JOIN orienta.cursos_academicos c ON c.id=i.curso_id
            WHERE i.alumno_id=%s AND i.id>%s ORDER BY i.id LIMIT %s""",
            (access[0],user,access[0],student_id,after,PAGE_SIZE+1)).fetchall()
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,alumno_id,accion)
            VALUES (%s,%s,%s,'LISTADO_INFORMES')""",(user,terminal_id,student_id))
        return {"items":[dict(zip(("id","titulo","estado","revision","inicio","fin","editar","validar"),row)) for row in rows[:PAGE_SIZE]],
                "next":rows[PAGE_SIZE-1][0] if len(rows)>PAGE_SIZE else None}

REPORT_TYPES={"seguimiento":"DEMO · Seguimiento","orientacion":"DEMO · Orientación","entrevista":"DEMO · Entrevista",**TITLES}

def create_report(conn,token,terminal_id,student_id,kind,previous_id=None):
    if _cursor(student_id)==0 or not isinstance(kind,str) or kind not in REPORT_TYPES:
        raise ValueError("Tipo de informe no válido")
    if kind in PREVIOUS_REQUIRED:
        if previous_id is None or _cursor(previous_id)==0:
            raise Conflict("Seleccione un informe previo revisado")
    elif previous_id is not None:
        raise ValueError("Informe previo no aplicable")
    with conn.transaction():
        user,role=authorize(conn,token,terminal_id)
        if role!="orientador":
            raise PermissionError("Acceso denegado")
        access=conn.execute("""SELECT editar FROM orienta.acceso_expediente
            WHERE alumno_id=%s AND usuario_id=%s FOR SHARE""",(student_id,user)).fetchone()
        if not access or not access[0]:
            raise PermissionError("Acceso denegado")
        course=conn.execute("""SELECT id,inicio FROM orienta.cursos_academicos
            WHERE estado='activo' FOR SHARE""").fetchone()
        if not course:
            raise Conflict("No existe un curso activo")
        enrolment=conn.execute("""SELECT g.ensenanza,g.nivel FROM orienta.matriculas m
            JOIN orienta.grupos g ON g.id=m.grupo_id AND g.curso_id=m.curso_id
            WHERE m.alumno_id=%s AND m.curso_id=%s FOR SHARE OF m""",(student_id,course[0])).fetchone()
        if not enrolment:
            raise Conflict("No existe matrícula en el curso activo")
        if not eligible(kind,enrolment[0],enrolment[1],course[1]):
            raise Conflict("Modelo incompatible con etapa, nivel o curso de referencia")
        if kind in PREVIOUS_REQUIRED:
            source=conn.execute("""SELECT i.id FROM orienta.informes i
                JOIN orienta.cursos_academicos c ON c.id=i.curso_id
                WHERE i.id=%s AND i.alumno_id=%s AND i.estado='revisado'
                AND i.titulo=ANY(%s) AND c.inicio<=(SELECT inicio FROM orienta.cursos_academicos WHERE id=%s)
                AND i.modificado<=now()""",(previous_id,student_id,[TITLES[k] for k in PREVIOUS_TYPES],course[0])).fetchone()
            if not source:
                raise Conflict("Informe previo no compatible")
        conn.execute("SELECT set_config('orienta.previous_id',%s,true)",(str(previous_id) if previous_id is not None else "",))
        conn.execute("SELECT set_config('orienta.editor_id',%s,true),set_config('orienta.terminal_id',%s,true)",(str(user),str(terminal_id)))
        row=conn.execute("""INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo)
            VALUES (%s,%s,%s,%s) RETURNING id,revision""",(student_id,course[0],user,REPORT_TYPES[kind])).fetchone()
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,accion,informe_id,alumno_id)
            VALUES (%s,%s,'CREACION_INFORME',%s,%s)""",(user,terminal_id,row[0],student_id))
        return {"id":row[0],"revision":row[1]}

def report_history(conn,token,terminal_id,report_id,after=0):
    after=_cursor(after)
    if _cursor(report_id)==0:
        raise ValueError("Informe no válido")
    with conn.transaction():
        user,role=authorize(conn,token,terminal_id)
        if role!="orientador" or not conn.execute("""SELECT 1 FROM orienta.informes i
            JOIN orienta.acceso_expediente a ON a.alumno_id=i.alumno_id
            WHERE i.id=%s AND a.usuario_id=%s FOR SHARE OF a""",(report_id,user)).fetchone():
            raise PermissionError("Acceso denegado")
        rows=conn.execute("""SELECT v.revision,v.titulo,v.contenido,v.estado,v.fecha,u.login,v.origen
            FROM orienta.informe_versiones v LEFT JOIN orienta.usuarios u ON u.id=v.editor_id
            WHERE v.informe_id=%s AND v.revision>%s ORDER BY v.revision LIMIT %s""",
            (report_id,after,PAGE_SIZE+1)).fetchall()
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,informe_id,accion)
            VALUES (%s,%s,%s,'CONSULTA_HISTORIAL')""",(user,terminal_id,report_id))
        return {"items":[dict(zip(("revision","titulo","contenido","estado","fecha","editor","origen"),
            (*row[:4],row[4].isoformat(),*row[5:]))) for row in rows[:PAGE_SIZE]],
            "next":rows[PAGE_SIZE-1][0] if len(rows)>PAGE_SIZE else None}

def restore_revision(conn,token,terminal_id,report_id,source_revision,expected_revision):
    """Copiar únicamente el contenido de una revisión previa como revisión nueva."""
    if not 0<_cursor(source_revision)<_cursor(expected_revision) or _cursor(report_id)==0:
        raise ValueError("Revisión incorrecta")
    with conn.transaction():
        user,role=authorize(conn,token,terminal_id)
        if role!="orientador":
            raise PermissionError("Acceso denegado")
        permitted=conn.execute("""SELECT a.editar,c.estado,i.titulo FROM orienta.acceso_expediente a
            JOIN orienta.informes i ON i.alumno_id=a.alumno_id
            JOIN orienta.cursos_academicos c ON c.id=i.curso_id
            WHERE i.id=%s AND a.usuario_id=%s FOR SHARE OF a,c""",(report_id,user)).fetchone()
        if not permitted or not permitted[0]:
            raise PermissionError("Acceso denegado")
        if permitted[1]=="cerrado":
            raise Conflict("Curso cerrado")
        source=conn.execute("""SELECT contenido FROM orienta.informe_versiones
            WHERE informe_id=%s AND revision=%s""",(report_id,source_revision)).fetchone()
        if not source:
            raise Conflict("Revisión no disponible")
        content=source[0]
        validate_payload(permitted[2],content)
        # No confiar en contenido aportado por el cliente; recuperar de PostgreSQL.
        # update_report revalida permisos y revisión dentro de la transacción externa.
        revision=update_report(conn,token,terminal_id,report_id,expected_revision,content)
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,informe_id,accion)
            VALUES (%s,%s,%s,%s)""",(user,terminal_id,report_id,
            f"RECUPERACION_REVISION_{source_revision}_COMO_{revision}"))
        return {"revision":revision,"origen":source_revision}

def finalize_report(conn,token,terminal_id,report_id,expected_revision):
    """Validación interna DEMO, no equivale a firma electrónica."""
    if _cursor(report_id)==0 or _cursor(expected_revision)==0:
        raise ValueError("Informe o revisión incorrectos")
    with conn.transaction():
        user,role=authorize(conn,token,terminal_id)
        if role!="orientador":
            raise PermissionError("Acceso denegado")
        permitted=conn.execute("""SELECT a.editar,c.estado,i.autor_id,i.titulo,i.contenido
            FROM orienta.acceso_expediente a JOIN orienta.informes i ON i.alumno_id=a.alumno_id
            JOIN orienta.cursos_academicos c ON c.id=i.curso_id
            WHERE i.id=%s AND a.usuario_id=%s FOR SHARE OF a,c""",(report_id,user)).fetchone()
        if not permitted or not permitted[0] or permitted[2]!=user:
            raise PermissionError("Solo el autor con permiso de edición puede validar")
        if permitted[1]!="activo":
            raise Conflict("El curso debe estar activo")
        try:
            validate_payload(permitted[3],permitted[4],complete=True)
        except ValueError:
            raise Conflict("Informe incompleto o incompatible") from None
        conn.execute("SELECT set_config('orienta.editor_id',%s,true),set_config('orienta.terminal_id',%s,true)",(str(user),str(terminal_id)))
        row=conn.execute("""UPDATE orienta.informes SET estado='revisado',revision=revision+1,modificado=now()
            WHERE id=%s AND revision=%s AND estado='borrador'
              AND orienta.contenido_completo(titulo,contenido)
            RETURNING revision""",(report_id,expected_revision)).fetchone()
        if not row:
            raise Conflict("Informe vacío, revisado o desactualizado")
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,informe_id,accion)
            VALUES (%s,%s,%s,'VALIDACION_INTERNA')""",(user,terminal_id,report_id))
        return {"revision":row[0],"estado":"revisado"}

def authorize_export(conn,token,terminal_id,report_id,expected_revision,fmt):
    if fmt not in ("pdf","docx","odt") or _cursor(report_id)==0 or _cursor(expected_revision)==0:
        raise ValueError("Formato o revisión incorrectos")
    with conn.transaction():
        row=read_report(conn,token,terminal_id,report_id,include_context=True)
        if row[3]!=expected_revision or row[4]!="revisado" or row[5] is None:
            raise Conflict("Informe no exportable")
        validate_payload(row[1],row[2],complete=True)
        user,_=authorize(conn,token,terminal_id)
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,informe_id,accion)
            VALUES (%s,%s,%s,%s)""",(user,terminal_id,report_id,f"AUTORIZACION_EXPORTACION_{fmt.upper()}_REV_{expected_revision}"))
        return dict(zip(("id","titulo","contenido","revision","estado","contexto"),row))

def authorize_print(conn,token,terminal_id,report_id,expected_revision):
    if _cursor(report_id)==0 or _cursor(expected_revision)==0:
        raise ValueError("Informe o revisión incorrectos")
    with conn.transaction():
        row=read_report(conn,token,terminal_id,report_id,include_context=True)
        if row[3]!=expected_revision or row[4]!="revisado" or row[5] is None:
            raise Conflict("Informe no imprimible")
        validate_payload(row[1],row[2],complete=True)
        user,_=authorize(conn,token,terminal_id)
        conn.execute("""INSERT INTO orienta.auditoria(usuario_id,terminal_id,informe_id,accion)
            VALUES (%s,%s,%s,%s)""",(user,terminal_id,report_id,f"AUTORIZACION_IMPRESION_REV_{expected_revision}"))
        return dict(zip(("id","titulo","contenido","revision","estado","contexto"),row))

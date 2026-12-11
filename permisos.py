"""Permisos de escritorio y auditoría individual de demostración.
No es frontera de seguridad frente al propietario del fichero/código.
"""
import sqlite3
from contextlib import contextmanager
from autenticacion import require

TABLE="accesos_demo"
TABLES=(TABLE,)
EDUCATION=frozenset(("cursos_academicos","ensenanzas","grupos","alumnado","matriculas","intervenciones",
 "actuaciones_detalle","seguimientos","solicitudes","solicitud_eventos","representantes","adjuntos","informes_demo",
 "perfil_alumno_demo","competencias_demo","referentes_demo","medidas_demo","medidas_revision_demo",
 "agenda_demo","agenda_eventos_demo","institucional_demo","neae_demo","neae_eventos_demo","protocolos_demo","protocolos_eventos_demo","asistencia_casos_demo","asistencia_eventos_demo","vocacion_demo","vocacion_eventos_demo","tutoria_demo","tutoria_eventos_demo","entidades_demo","coordinacion_demo"))
TRACKED=EDUCATION|{"centro_demo"}
EVENTS=frozenset(("LECTURA_EXPEDIENTE","LECTURA_GRUPO","LECTURA_HISTORIAL","LECTURA_INFORME",
 "LECTURA_TUTORIA","LECTURA_COORDINACION","LECTURA_VOCACION","LECTURA_ASISTENCIA","LECTURA_PROTOCOLO","LECTURA_NEAE","LECTURA_INSTITUCIONAL","EXPORTACION_INTENTO","EXPORTACION_COMPLETADA","LECTURA_ADJUNTO"))
ACTIVE={}
def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS accesos_demo (
      id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL,
      fecha TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
      evento TEXT NOT NULL,recurso TEXT NOT NULL,registro_id INTEGER,formato TEXT)""")
def prepare(db):
    db.create_function("orienta_actor",0,lambda:None)
def install_triggers(db):
    for table in sorted(TRACKED):
        for op,ref in (("INSERT","NEW"),("UPDATE","NEW"),("DELETE","OLD")):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS actor_{table}_{op} AFTER {op} ON {table}
                WHEN orienta_actor() IS NOT NULL
                BEGIN INSERT INTO accesos_demo(usuario_id,evento,recurso,registro_id)
                VALUES (orienta_actor(),'{op}','{table}',{ref}.id); END""")
def authorizer(role):
    read={"centro_demo",TABLE} if role=="administrador" else set(EDUCATION)|{"centro_demo"}
    write={"centro_demo"} if role=="administrador" else set(EDUCATION)
    def authorize(action,a,b,database,source):
        if database not in (None,"main"):
            return sqlite3.SQLITE_DENY
        if action==sqlite3.SQLITE_READ:
            return sqlite3.SQLITE_OK if a in read else sqlite3.SQLITE_DENY
        if action in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE):
            if a in write:
                return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_INSERT and a=="audit_demo" and source and source.startswith("audit_") and source.removeprefix("audit_").rsplit("_",1)[0] in write:
                return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_INSERT and a==TABLE and (source is None or (source.startswith("actor_") and source.removeprefix("actor_").rsplit("_",1)[0] in write)):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_TRANSACTION,sqlite3.SQLITE_SAVEPOINT,sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_FUNCTION and (b or "").lower() not in ("load_extension","writefile","readfile","fts3_tokenizer"):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    return authorize
@contextmanager
def restricted(db,session):
    require(db,session)
    if id(db) in ACTIVE:
        raise RuntimeError("Sesión de escritorio ya instalada.")
    if not hasattr(db,"set_authorizer"):
        raise RuntimeError("Motor sin autorización SQL; no se abre el escritorio.")
    db.create_function("orienta_actor",0,lambda:session.user_id)
    try:
        db.set_authorizer(authorizer(session.role))
        ACTIVE[id(db)]=session
        yield
    finally:
        ACTIVE.pop(id(db),None)
        db.set_authorizer(None)
        prepare(db)
def revoke_desktop(db):
    """Denegar SQL antes de destruir ventanas; restricted restaura el motor al salir."""
    if id(db) not in ACTIVE:raise PermissionError("No hay sesión de escritorio.")
    db.set_authorizer(lambda *_:sqlite3.SQLITE_DENY)

def record(db,event,resource,record_id=None,fmt=None):
    session=ACTIVE.get(id(db))
    if session is None: # modo temporal independiente
        return
    if event not in EVENTS or resource not in TRACKED or fmt not in (None,"pdf","docx","odt"):
        raise ValueError("Evento de auditoría desconocido.")
    with db:
        db.execute("INSERT INTO accesos_demo(usuario_id,evento,recurso,registro_id,formato) VALUES (?,?,?,?,?)",
                   (session.user_id,event,resource,record_id,fmt))
def audit_rows(db):
    session=ACTIVE.get(id(db))
    if session is None or session.role!="administrador":
        raise PermissionError("Consulta reservada al administrador técnico.")
    return db.execute("SELECT fecha,usuario_id,evento,recurso,registro_id,formato FROM accesos_demo ORDER BY id DESC LIMIT 500").fetchall()

"""Preparación inicial del servidor DEMO sobre PostgreSQL ya instalado.
Ejecutar localmente con una cuenta de aprovisionamiento autorizada.
No utilizar datos reales. No modifica instalaciones existentes.
"""
import json
import os
import secrets
import uuid
from pathlib import Path
import tempfile
import shutil
from contextlib import contextmanager
import psycopg
from psycopg import sql
from auth import password_digest
from pki import create_ca, issue_server, create_terminal_request, issue_terminal, private_pem, cert_pem, write_new

@contextmanager
def private_stage(parent):
    # tempfile.TemporaryDirectory utiliza mkdir(0700), que en Python 3.13
    # para Windows sustituye la DACL heredada por otra ligada al usuario.
    # El padre Windows debe estar ya protegido por el instalador.
    if os.name!="nt":
        with tempfile.TemporaryDirectory(dir=parent,prefix=".orienta-server-") as tmp:
            yield Path(tmp)
        return
    tmp=parent/(".orienta-server-"+uuid.uuid4().hex)
    tmp.mkdir(mode=0o777)
    try:
        yield tmp
    finally:
        shutil.rmtree(tmp)

def prepare(owner_dsn, destination, hostname, addresses=()):
    destination=Path(destination)
    if destination.exists():
        raise FileExistsError("Configuración existente; no sobrescribir")
    destination.parent.mkdir(parents=True,exist_ok=True)
    role="orienta_demo_"+secrets.token_hex(8)
    db_password=secrets.token_urlsafe(36)
    passwords={r:secrets.token_urlsafe(36) for r in ("administrador","orientador")}
    terminal=uuid.uuid4()
    with private_stage(destination.parent) as tmp:
        stage=tmp/"ready"
        # Windows 3.13: conservar la ACL administrativa heredada del padre.
        stage.mkdir(mode=0o777 if os.name=="nt" else 0o700)
        ca_key,ca=create_ca()
        server_key,server=issue_server(ca_key,ca,hostname,addresses)
        client_key,csr=create_terminal_request(terminal)
        client=issue_terminal(ca_key,ca,terminal,csr)
        for filename,data in (
            ("ca.key",private_pem(ca_key)),("ca.pem",cert_pem(ca)),
            ("server.key",private_pem(server_key)),("server.pem",cert_pem(server)),
            ("local-terminal.key",private_pem(client_key)),("local-terminal.pem",cert_pem(client))):
            write_new(stage/filename,data)
        write_new(stage/"initial.json",json.dumps({"db_role":role,"db_password":db_password,
            "users":passwords,"terminal":str(terminal),"hostname":hostname}).encode())
        with psycopg.connect(owner_dsn,autocommit=True) as db:
            if db.execute("SELECT to_regnamespace('orienta')").fetchone()[0] is not None:
                raise FileExistsError("Esquema orienta existente")
            # schema.sql contiene BEGIN y COMMIT; quitar delimitadores externos
            # para incluir toda la inicialización en una sola transacción.
            schema=Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
            schema=schema.replace("BEGIN;","",1).rsplit("COMMIT;",1)[0]
            with db.transaction():
                db.execute(schema)
                db.execute(sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD {}").format(sql.Identifier(role),sql.Literal(db_password)))
                for r,password in passwords.items():
                    db.execute("INSERT INTO orienta.usuarios(login,rol,digest) VALUES (%s,%s,%s)",(r,r,password_digest(password)))
                db.execute("INSERT INTO orienta.terminales VALUES (%s,%s,true)",(terminal,"SERVIDOR-DEMO"))
                db.execute(sql.SQL("GRANT USAGE ON SCHEMA orienta TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA orienta TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("REVOKE ALL ON orienta.centro_config,orienta.perfil_profesional FROM {}").format(sql.Identifier(role)))
                # PostgreSQL exige UPDATE sobre al menos una columna para SELECT FOR SHARE.
                # Concederlo solo sobre identificadores, sin permitir cambiar roles,
                # contraseñas ni indicadores de autorización por esta vía.
                for table,column in (("usuarios","id"),("terminales","id"),("acceso_expediente","usuario_id"),("cursos_academicos","id"),("matriculas","alumno_id")):
                    db.execute(sql.SQL("GRANT UPDATE ({}) ON orienta.{} TO {}").format(sql.Identifier(column),sql.Identifier(table),sql.Identifier(role)))
                db.execute(sql.SQL("GRANT INSERT, UPDATE ON orienta.sesiones TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("GRANT UPDATE ON orienta.informes TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("GRANT INSERT (alumno_id,curso_id,autor_id,titulo) ON orienta.informes TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("GRANT USAGE ON SEQUENCE orienta.informes_id_seq TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("GRANT INSERT ON orienta.auditoria TO {}").format(sql.Identifier(role)))
                db.execute(sql.SQL("GRANT USAGE ON SEQUENCE orienta.auditoria_id_seq TO {}").format(sql.Identifier(role)))
            # Si falla la publicación después del commit, conservar la configuración
            # en una ruta de recuperación; jamás reinicializar el esquema.
            try:
                stage.rename(destination)
            except OSError:
                recovery=destination.parent/("recuperacion-"+role)
                stage.rename(recovery)
                raise
    return destination

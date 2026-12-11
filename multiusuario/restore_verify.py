"""Restauración de prueba aislada. Nunca sustituye la base activa."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import uuid
import psycopg
from psycopg import sql
from backup_windows import _execute, MAX_BYTES
from windows_bootstrap import dpapi
from pki import write_new

def verify_backup(root, filename):
    if os.name != "nt":
        raise RuntimeError("Requiere Windows")
    root=Path(root)
    folder=root/"Backups"
    path=folder/filename
    if Path(filename).name != filename or not filename.endswith(".dump.dpapi"):
        raise ValueError("Nombre de copia incorrecto")
    metadata=folder/(filename.removesuffix(".dump.dpapi")+".json")
    for p in (folder,path,metadata):
        if p.lstat().st_file_attributes & 0x400:
            raise PermissionError("Ruta redirigida")
    if path.stat().st_size>MAX_BYTES+1048576 or metadata.stat().st_size>8192:
        raise ValueError("Copia demasiado grande")
    manifest=json.loads(metadata.read_text(encoding="utf-8"))
    encrypted=path.read_bytes()
    if manifest["format"]!="orienta-demo-dpapi-v1" or manifest["sha256"]!=hashlib.sha256(encrypted).hexdigest() or manifest["bytes"]!=len(encrypted):
        raise ValueError("Integridad incorrecta")
    data=dpapi(encrypted,True)
    if not 0<len(data)<=MAX_BYTES:
        raise ValueError("Tamaño incorrecto")
    password=dpapi((root/"Configuration"/"postgres-owner.dpapi").read_bytes(),True).decode()
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("PG")}
    env["PGPASSWORD"]=password
    name="orienta_verify_"+uuid.uuid4().hex
    params=dict(host="127.0.0.1",port=55432,user="orienta_owner",password=password,connect_timeout=5)
    with psycopg.connect(**params,dbname="postgres",autocommit=True) as owner:
        owner.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
        try:
            with tempfile.TemporaryDirectory(dir=folder,prefix=".restore-") as tmp:
                dump=Path(tmp)/"verify.dump"
                write_new(dump,data)
                _execute(root/"PostgreSQL"/"bin"/"pg_restore.exe",["--host=127.0.0.1","--port=55432","--username=orienta_owner","--no-password","--exit-on-error","--single-transaction","--no-owner","--no-privileges","--dbname="+name,str(dump)],env)
                with psycopg.connect(**params,dbname=name,autocommit=True) as restored:
                    counts={}
                    for table in ("usuarios","terminales","alumnado","informes","acceso_expediente","auditoria"):
                        counts[table]=restored.execute(sql.SQL("SELECT count(*) FROM orienta.{}").format(sql.Identifier(table))).fetchone()[0]
                    if restored.execute("SELECT count(*) FROM orienta.alumnado WHERE cial !~ '^Z00Z[0-9]{5}[A-Z]$'").fetchone()[0]:
                        raise ValueError("Datos fuera del ámbito DEMO")
            return counts
        finally:
            owner.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))

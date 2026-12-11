"""Copia lógica local de PostgreSQL, solo Orienta360 DEMO.
El resultado es un archivo cifrado con DPAPI de ámbito máquina.
No copiar ni restaurar automáticamente sobre instalaciones reales.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from datetime import datetime, timezone
from windows_bootstrap import dpapi
from pki import write_new

MAX_BYTES=128*1024*1024

def _execute(executable,args,env):
    result=subprocess.run([str(executable),*args],env=env,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,timeout=300,check=False)
    if result.returncode:
        raise RuntimeError("Herramienta PostgreSQL no completada")
    return result.stdout

def create_backup(root):
    if os.name!="nt":
        raise RuntimeError("Requiere Windows")
    root=Path(root)
    destination=root/"Backups"
    config=root/"Configuration"
    tools=root/"PostgreSQL"/"bin"
    for folder in (root,destination,config,tools):
        if not folder.is_dir() or folder.lstat().st_file_attributes & 0x400:
            raise PermissionError("Directorio no válido")
    password=dpapi((config/"postgres-owner.dpapi").read_bytes(),True).decode("utf-8")
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("PG")}
    env["PGPASSWORD"]=password
    with tempfile.TemporaryDirectory(dir=destination,prefix=".backup-") as tmp:
        folder=Path(tmp)
        plain=folder/"database.dump"
        check=folder/"check.dump"
        _execute(tools/"pg_dump.exe",["--host=127.0.0.1","--port=55432","--username=orienta_owner",
            "--dbname=orienta360","--no-password","--format=custom","--file="+str(plain)],env)
        if not 0<plain.stat().st_size<=MAX_BYTES:
            raise ValueError("Tamaño fuera del límite DEMO")
        data=plain.read_bytes()
        encrypted=dpapi(data)
        recovered=dpapi(encrypted,True)
        if recovered!=data:
            raise RuntimeError("Verificación DPAPI fallida")
        write_new(check,recovered)
        listing=_execute(tools/"pg_restore.exe",["--list",str(check)],env)
        if not all(name in listing for name in (b"orienta",b"usuarios",b"informes",b"alumnado")):
            raise RuntimeError("Catálogo de copia incompleto")
        stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        final=destination/("orienta-"+stamp+".dump.dpapi")
        metadata=destination/("orienta-"+stamp+".json")
        write_new(final,encrypted)
        write_new(metadata,json.dumps({"format":"orienta-demo-dpapi-v1","utc":stamp,
            "bytes":len(encrypted),"sha256":hashlib.sha256(encrypted).hexdigest(),
            "verification":"dpapi-roundtrip-and-pg_restore-list",
            "scope":"database-only; machine-bound"},indent=2).encode("utf-8"))
    return final

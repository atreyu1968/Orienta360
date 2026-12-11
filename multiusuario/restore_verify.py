"""Revalidar exclusivamente copias locales generadas por Orienta360 DEMO."""
import hashlib
import hmac
import json
import os
import re
from pathlib import Path
import tempfile
from backup_windows import _restore_check,MAX_BYTES
from windows_bootstrap import dpapi
from pki import write_new

NAME=re.compile(r"orienta-[0-9]{8}T[0-9]{12}Z\.dump\.dpapi")

def read_manifest(root,filename):
    if not isinstance(filename,str) or not NAME.fullmatch(filename):
        raise ValueError("Nombre de copia incorrecto")
    folder=Path(root)/"Backups"
    path=folder/filename
    metadata=folder/(filename.removesuffix(".dump.dpapi")+".json")
    for p in (folder,path,metadata):
        if p.lstat().st_file_attributes & 0x400:
            raise PermissionError("Ruta redirigida")
    if not path.is_file() or not metadata.is_file() or not 0<path.stat().st_size<=MAX_BYTES+1048576 or metadata.stat().st_size>8192:
        raise ValueError("Archivo no válido")
    manifest=json.loads(metadata.read_text(encoding="utf-8"))
    if manifest["format"]!="orienta-demo-dpapi-v1" or manifest["bytes"]!=path.stat().st_size:
        raise ValueError("Metadatos incompatibles")
    if not re.fullmatch(r"[a-f0-9]{64}",manifest["sha256"]):
        raise ValueError("Huella incorrecta")
    if manifest["utc"]!=filename.removeprefix("orienta-").removesuffix(".dump.dpapi"):
        raise ValueError("Fecha inconsistente")
    return path,manifest

def verify_backup(root,filename):
    if os.name!="nt":
        raise RuntimeError("Requiere Windows")
    root=Path(root)
    path,manifest=read_manifest(root,filename)
    encrypted=path.read_bytes()
    if not hmac.compare_digest(manifest["sha256"],hashlib.sha256(encrypted).hexdigest()):
        raise ValueError("Integridad incorrecta")
    data=dpapi(encrypted,True)
    if not 0<len(data)<=MAX_BYTES:
        raise ValueError("Tamaño incorrecto")
    password=dpapi((root/"Configuration"/"postgres-owner.dpapi").read_bytes(),True).decode()
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("PG")}
    env["PGPASSWORD"]=password
    with tempfile.TemporaryDirectory(dir=path.parent,prefix=".restore-") as tmp:
        dump=Path(tmp)/"verify.dump"
        write_new(dump,data)
        counts=_restore_check(root/"PostgreSQL"/"bin",dump,env)
        recorded=manifest.get("restored_counts")
        if recorded is not None and counts!=recorded:
            raise RuntimeError("Recuentos distintos de los registrados")
    return counts

def list_backups(root):
    folder=Path(root)/"Backups"
    if folder.lstat().st_file_attributes & 0x400:
        raise PermissionError("Ruta redirigida")
    rows=[]
    for p in sorted(folder.glob("orienta-*.dump.dpapi"),reverse=True):
        if not NAME.fullmatch(p.name):
            continue
        try:
            _,manifest=read_manifest(root,p.name)
            rows.append((p.name,manifest["utc"],manifest["bytes"],
                "Registro de restauración" if manifest.get("verification")=="dpapi-roundtrip-and-temporary-db-restore" else "Sin restauración registrada"))
        except (OSError,ValueError,TypeError,KeyError):
            rows.append((p.name,"",0,"Metadatos incorrectos"))
    return rows

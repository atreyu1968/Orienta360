"""Puente de inicialización Windows, exclusivamente DEMO.
Ejecutar como administrador local desde el instalador, con directorios privados
ya preparados y PostgreSQL exclusivo en 127.0.0.1:55432.
No recibir secretos por argumentos ni imprimirlos.
"""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import socket
import psycopg
from psycopg.conninfo import make_conninfo
from bootstrap_server import prepare
from pki import write_new

class Blob(ctypes.Structure):
    _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]

def dpapi(data,decrypt=False):
    if os.name!="nt":
        raise RuntimeError("Requiere Windows")
    src=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
    inp=Blob(len(data),src)
    out=Blob()
    crypt=ctypes.WinDLL("crypt32",use_last_error=True)
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.LocalFree.argtypes=[ctypes.c_void_p]
    kernel.LocalFree.restype=ctypes.c_void_p
    fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,
                 ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    fn.restype=wintypes.BOOL
    try:
        # CRYPTPROTECT_UI_FORBIDDEN | CRYPTPROTECT_LOCAL_MACHINE (solo cifrado).
        if not fn(ctypes.byref(inp),None,None,None,None,1 if decrypt else 5,ctypes.byref(out)):
            raise ctypes.WinError(ctypes.get_last_error())
        return ctypes.string_at(out.pbData,out.cbData)
    finally:
        ctypes.memset(src,0,len(data))
        if out.pbData:
            ctypes.memset(out.pbData,0,out.cbData)
            kernel.LocalFree(out.pbData)

def initialize(root):
    root=Path(root)
    config=root/"Configuration"
    dest=config/"instance"
    if dest.exists():
        raise FileExistsError("Instancia existente: no modificar")
    password=dpapi((config/"postgres-owner.dpapi").read_bytes(),True).decode("utf-8")
    dsn=make_conninfo(host="127.0.0.1",port=55432,user="orienta_owner",
                      password=password,dbname="postgres",connect_timeout=5)
    with psycopg.connect(dsn,autocommit=True) as db:
        if db.execute("SELECT 1 FROM pg_database WHERE datname='orienta360'").fetchone():
            raise FileExistsError("Base existente: conservar")
        db.execute("CREATE DATABASE orienta360")
    owner=make_conninfo(dsn,dbname="orienta360")
    prepare(owner,dest,socket.gethostname(),["127.0.0.1"])
    # Los archivos permanecen en el directorio administrativo privado.
    # Convertir credenciales de inicialización en dos blobs independientes.
    initial=dest/"initial.json"
    values=json.loads(initial.read_text(encoding="utf-8"))
    service=make_conninfo(host="127.0.0.1",port=55432,dbname="orienta360",
                          user=values["db_role"],password=values["db_password"],connect_timeout=5)
    with psycopg.connect(service,autocommit=True) as db:
        if db.execute("SELECT rolsuper FROM pg_roles WHERE rolname=current_user").fetchone()[0]:
            raise RuntimeError("Cuenta técnica no restringida")
    for filename,payload in (
        ("service.dpapi",service.encode()),
        ("users.dpapi",json.dumps(values["users"]).encode())):
        blob=dpapi(payload)
        if dpapi(blob,True)!=payload:
            raise RuntimeError("Verificación DPAPI fallida")
        write_new(dest/filename,blob)
    write_new(dest/"terminal.json",json.dumps({"terminal":values["terminal"],
            "hostname":values["hostname"],"url":"https://127.0.0.1:8443"}).encode())
    initial.unlink()

def main():
    if os.name!="nt":
        return 1
    try:
        initialize(Path(os.environ["ProgramData"])/"Orienta360-Server-DEMO")
        print("Inicialización DEMO completada.")
        return 0
    except Exception:
        # No incluir mensajes de excepción: podrían contener credenciales.
        print("Inicialización no completada. Conservar directorios para diagnóstico.")
        return 1

if __name__=="__main__":
    raise SystemExit(main())

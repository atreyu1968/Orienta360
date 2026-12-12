"""Prueba local de una instalación DEMO, con credenciales iniciales DPAPI."""
import json
import os
from pathlib import Path
import psycopg
from client import Client
from operations import token_hash
from windows_bootstrap import dpapi
from network_policy import load_policy

def smoke(root):
    root=Path(root)
    config=root/"Configuration"/"instance"
    users=json.loads(dpapi((config/"users.dpapi").read_bytes(),True))
    dsn=dpapi((config/"service.dpapi").read_bytes(),True).decode()
    def client():
        return Client(load_policy(root/"Runtime"/"network.json").url,str(config/"ca.pem"),
                      str(config/"local-terminal.pem"),str(config/"local-terminal.key"))
    a,b=client(),client()
    try:
        try:
            a.login("orientador","incorrecta")
        except PermissionError:
            pass
        else:
            raise AssertionError("Contraseña incorrecta aceptada")
        a.login("orientador",users["orientador"])
        b.login("orientador",users["orientador"])
        if not a.token or not b.token or a.token==b.token:
            raise AssertionError("Sesiones no independientes")
        ha,hb=token_hash(a.token),token_hash(b.token)
        with psycopg.connect(dsn,autocommit=True) as db:
            def active(h):
                row=db.execute("SELECT revocada IS NULL FROM orienta.sesiones WHERE token_hash=%s",(h,)).fetchone()
                return bool(row and row[0])
            if not active(ha) or not active(hb):
                raise AssertionError("Sesiones no registradas")
            a.logout()
            if active(ha) or not active(hb):
                raise AssertionError("Cierre no independiente")
            b.logout()
            if active(hb):
                raise AssertionError("Sesión no revocada")
    finally:
        for c in (a,b):
            if c.token:
                c.logout()

if __name__=="__main__":
    try:
        smoke(Path(os.environ["ProgramData"])/"Orienta360-Server-DEMO")
        print("Prueba HTTPS y dos sesiones locales superada.")
    except Exception:
        print("Prueba de instalación fallida; revisar en entorno DEMO.")
        raise SystemExit(1) from None

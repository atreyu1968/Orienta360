"""Intercambio de archivos públicos de incorporación DEMO.
La identidad, la huella de la solicitud, la CA y la dirección del servidor
se confirman mediante un canal de confianza independiente.
Nunca exportar terminal.key ni credenciales de PostgreSQL.
"""
import json
import re
import uuid
from pathlib import Path
from urllib.parse import urlsplit
from enrollment import fingerprint, finish_request, approve_request
from pki import write_new, cert_pem

def load_public(path, fields):
    with Path(path).open("rb") as f:
        raw=f.read(32769)
    if len(raw)>32768:
        raise ValueError("Paquete demasiado grande")
    data=json.loads(raw)
    if not isinstance(data,dict) or set(data)!=set(fields) or not all(isinstance(v,str) for v in data.values()):
        raise ValueError("Formato no válido")
    if data["version"]!="1":
        raise ValueError("Versión no compatible")
    return data

def export_request(destination, output):
    dest=Path(destination)
    uid=str(uuid.UUID((dest/"terminal.id").read_text(encoding="ascii")))
    csr=(dest/"terminal.csr").read_bytes()
    write_new(output,json.dumps({"version":"1","id":uid,"csr":csr.decode("ascii")}).encode("utf-8"))
    return uid,fingerprint(csr)

def server_url(url):
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.port!=8443 or p.username or p.password or p.query or p.fragment or p.path not in ("","/"):
        raise ValueError("Dirección HTTPS de servidor no válida")
    return url.rstrip("/")

def approve_file(conn,ca_key,ca,request,output,expected_id,expected_sha,label,url):
    url=server_url(url)
    data=load_public(request,("version","id","csr"))
    uid=str(uuid.UUID(expected_id))
    if data["id"]!=uid or not re.fullmatch(r"[a-fA-F0-9]{64}",expected_sha):
        raise PermissionError("Solicitud no coincide")
    output=Path(output)
    if output.exists():
        raise FileExistsError("Respuesta existente")
    ca_pem=cert_pem(ca)
    # Si la escritura falla, revertir el registro del terminal.
    # Si falla el commit tras escribir, la respuesta queda inutilizable
    # hasta resolver administrativamente la autorización.
    with conn.transaction():
        certificate=approve_request(conn,ca_key,ca,data["csr"].encode("ascii"),uid,expected_sha,label)
        write_new(output,json.dumps({"version":"1","id":uid,"certificate":certificate.decode("ascii"),
              "ca":ca_pem.decode("ascii"),"url":url}).encode("utf-8"))
    return fingerprint(ca_pem)

def import_response(destination,response,trusted_ca_sha256,trusted_url):
    data=load_public(response,("version","id","certificate","ca","url"))
    dest=Path(destination)
    uid=str(uuid.UUID((dest/"terminal.id").read_text(encoding="ascii")))
    url=server_url(trusted_url)
    if uid!=data["id"] or server_url(data["url"])!=url:
        raise PermissionError("Identidad o dirección inesperada")
    config=dest/"connection.json"
    payload=json.dumps({"version":"1","url":url,"id":uid},sort_keys=True).encode("utf-8")
    if config.exists() and config.read_bytes()!=payload:
        raise FileExistsError("Configuración existente distinta")
    finish_request(dest,data["certificate"].encode("ascii"),data["ca"].encode("ascii"),trusted_ca_sha256)
    if not config.exists():
        write_new(config,payload)
    return uuid.UUID(uid)

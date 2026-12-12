"""Preparación administrativa de LAN DEMO. No abre puertos ni cambia el servicio."""
import json
import os
from pathlib import Path
import socket
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from network_policy import parse_policy,validate_certificate
from pki import issue_server,private_pem,cert_pem,write_new

def prepare_lan(root,address,subnet):
    if os.name!="nt":
        raise RuntimeError("Requiere Windows")
    root=Path(root)
    config=root/"Configuration"
    instance=config/"instance"
    runtime=root/"Runtime"
    stage=config/"lan-stage"
    raw={"version":1,"mode":"lan","bind":address,"subnet":subnet}
    policy=parse_policy(raw)
    for folder in (root,config,instance,runtime):
        if not folder.is_dir() or folder.lstat().st_file_attributes & 0x400:
            raise PermissionError("Directorio no válido")
    if stage.exists() or (runtime/"network.json").exists():
        raise FileExistsError("Configuración previa: conservar")
    ca_bytes=(instance/"ca.pem").read_bytes()
    if ca_bytes!=(runtime/"ca.pem").read_bytes():
        raise ValueError("Autoridad inconsistente")
    ca=x509.load_pem_x509_certificate(ca_bytes)
    key=serialization.load_pem_private_key((instance/"ca.key").read_bytes(),password=None)
    server_key,server=issue_server(key,ca,socket.gethostname(),[policy.bind,"127.0.0.1"])
    server.verify_directly_issued_by(ca)
    certificate=cert_pem(server)
    validate_certificate(policy,certificate)
    # El directorio Configuration debe conservar su ACL privada del instalador.
    stage.mkdir(mode=0o777)
    for name,data in (("server.key",private_pem(server_key)),("server.pem",certificate),
                      ("network.json",json.dumps(raw).encode("utf-8"))):
        write_new(stage/name,data)
    return stage

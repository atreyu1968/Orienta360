"""Incorporación offline de terminales DEMO mediante CSR.
El operador comprueba por un canal de confianza el UUID y la huella de
la solicitud ANTES de firmar. No distribuye claves privadas del servidor.
En Windows utilizar directorios con ACL privadas; mode=0700 no basta.
"""
import hashlib
import os
import hmac
import uuid
from datetime import datetime, timezone
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.x509.oid import ExtendedKeyUsageOID
from pki import create_terminal_request, issue_terminal, private_pem, cert_pem, write_new, name

def fingerprint(data):
    return hashlib.sha256(data).hexdigest()

def create_request(destination):
    destination=Path(destination)
    # En Windows 3.13, mode=0700 crea una DACL propia. Heredar en su lugar
    # la DACL del directorio privado verificado por terminal_wizard.
    destination.mkdir(mode=0o777 if os.name=="nt" else 0o700,parents=False,exist_ok=False)
    identity=uuid.uuid4()
    key,csr=create_terminal_request(identity)
    write_new(destination/"terminal.key",private_pem(key))
    write_new(destination/"terminal.csr",csr)
    write_new(destination/"terminal.id",str(identity).encode("ascii"))
    return identity,fingerprint(csr)

def approve_request(conn,ca_key,ca_cert,csr_pem,approved_id,approved_sha256,label):
    """Solo operador administrativo local con conexión de propietario."""
    identity=uuid.UUID(str(approved_id))
    if not hmac.compare_digest(fingerprint(csr_pem),approved_sha256.lower()):
        raise PermissionError("Huella de solicitud no coincide")
    if not isinstance(label,str) or not 1<=len(label)<=80 or any(ord(c)<32 for c in label):
        raise ValueError("Nombre de terminal no válido")
    cert=issue_terminal(ca_key,ca_cert,identity,csr_pem)
    with conn.transaction():
        # No reemplazar ni volver a autorizar identidades previas.
        conn.execute("INSERT INTO orienta.terminales(id,nombre,autorizado) VALUES (%s,%s,true)",(identity,label))
    return cert_pem(cert)

def finish_request(destination,certificate,ca_pem,trusted_ca_sha256):
    destination=Path(destination)
    identity=uuid.UUID((destination/"terminal.id").read_text(encoding="ascii"))
    if not hmac.compare_digest(fingerprint(ca_pem),trusted_ca_sha256.lower()):
        raise PermissionError("Autoridad no reconocida")
    ca=x509.load_pem_x509_certificate(ca_pem)
    cert=x509.load_pem_x509_certificate(certificate)
    cert.verify_directly_issued_by(ca)
    now=datetime.now(timezone.utc)
    if not ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
        raise PermissionError("Autoridad inválida")
    for item in (ca,cert):
        if not item.not_valid_before_utc<=now<=item.not_valid_after_utc:
            raise PermissionError("Certificado fuera de vigencia")
    if cert.subject!=name(str(identity)):
        raise PermissionError("Identidad del certificado incorrecta")
    if ExtendedKeyUsageOID.CLIENT_AUTH not in cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value:
        raise PermissionError("Certificado no válido para terminal")
    key=serialization.load_pem_private_key((destination/"terminal.key").read_bytes(),password=None)
    def pub(k):
        return k.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    if pub(key.public_key())!=pub(cert.public_key()):
        raise PermissionError("Certificado no corresponde a la clave local")
    # Publicar cada fichero sin sobrescribir; permitir reanudar si ya coincide.
    for filename,data in (("ca.pem",ca_pem),("terminal.pem",certificate)):
        target=destination/filename
        if target.exists() and target.read_bytes()!=data:
            raise FileExistsError("Certificado previo distinto: no sobrescribir")
    for filename,data in (("ca.pem",ca_pem),("terminal.pem",certificate)):
        target=destination/filename
        if not target.exists():
            write_new(target,data)
    return identity

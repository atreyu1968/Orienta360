"""PKI experimental de Orienta360. Solo datos sintéticos.
CA privada dedicada; la clave de la CA nunca sale del servidor.
El terminal crea su propia clave y CSR; la autorización precede a la firma.
El instalador deberá proteger los directorios mediante ACL de Windows.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import ipaddress
import uuid
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

def name(cn):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,cn)])

def key():
    return ec.generate_private_key(ec.SECP256R1())

def private_pem(k):
    return k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())

def cert_pem(c):
    return c.public_bytes(serialization.Encoding.PEM)

def builder(subject,issuer,pub,days):
    now=datetime.now(timezone.utc)
    return (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer)
            .public_key(pub).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(minutes=5)).not_valid_after(now+timedelta(days=days)))

def create_ca():
    k=key()
    n=name("Orienta360 DEMO Private CA")
    c=(builder(n,n,k.public_key(),3650)
       .add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True)
       .add_extension(x509.KeyUsage(False,False,False,False,False,True,True,None,None),critical=True)
       .add_extension(x509.SubjectKeyIdentifier.from_public_key(k.public_key()),critical=False)
       .sign(k,hashes.SHA256()))
    return k,c

def issue_server(ca_key,ca_cert,hostname,addresses=()):
    if not hostname or len(hostname)>253:
        raise ValueError("Nombre de servidor requerido")
    k=key()
    san=[x509.DNSName(hostname)]
    san.extend(x509.IPAddress(ipaddress.ip_address(a)) for a in addresses)
    c=(builder(name(hostname),ca_cert.subject,k.public_key(),365)
       .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
       .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
       .add_extension(x509.SubjectAlternativeName(san),critical=False)
       .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),critical=False)
       .sign(ca_key,hashes.SHA256()))
    return k,c

def create_terminal_request(terminal_id):
    terminal_id=str(uuid.UUID(str(terminal_id)))
    k=key()
    csr=x509.CertificateSigningRequestBuilder().subject_name(name(terminal_id)).sign(k,hashes.SHA256())
    return k,csr.public_bytes(serialization.Encoding.PEM)

def issue_terminal(ca_key,ca_cert,approved_id,csr_pem):
    """Solo llamar tras autorización institucional de un UUID concreto."""
    if len(csr_pem)>8192:
        raise ValueError("CSR demasiado grande")
    approved_id=str(uuid.UUID(str(approved_id)))
    csr=x509.load_pem_x509_csr(csr_pem)
    pub=csr.public_key()
    if not csr.is_signature_valid or csr.subject!=name(approved_id):
        raise PermissionError("Solicitud de identidad no autorizada")
    if not isinstance(pub,ec.EllipticCurvePublicKey) or not isinstance(pub.curve,ec.SECP256R1):
        raise ValueError("Clave de terminal incompatible")
    # No copiar extensiones solicitadas por el cliente.
    return (builder(name(approved_id),ca_cert.subject,pub,365)
            .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]),critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),critical=False)
            .sign(ca_key,hashes.SHA256()))

def write_new(path,data):
    # No sobrescribir claves ni certificados existentes.
    import os
    fd=os.open(Path(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

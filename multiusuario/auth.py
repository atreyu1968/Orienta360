"""Autenticación central DEMO. La identidad del terminal procede del TLS mutuo."""
import secrets
import hashlib
import hmac
from operations import start_session

ROUNDS=600_000

def password_digest(password):
    if not isinstance(password,str) or not 16<=len(password)<=256:
        raise ValueError("Contraseña de 16 a 256 caracteres")
    salt=secrets.token_bytes(32)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,ROUNDS)
    return f"pbkdf2-sha256:{salt.hex()}:{digest.hex()}"

def verify(password, encoded):
    if not isinstance(password,str) or len(password)>256:
        password=""
    valid=True
    try:
        algorithm,salt,digest=encoded.split(":")
        salt,digest=bytes.fromhex(salt),bytes.fromhex(digest)
        if algorithm!="pbkdf2-sha256" or len(salt)!=32 or len(digest)!=32:
            raise ValueError()
    except (ValueError,AttributeError):
        salt,digest=b"\0"*32,b"\0"*32
        valid=False
    actual=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,ROUNDS)
    return hmac.compare_digest(actual,digest) and valid

def login(conn, username, password, terminal_id):
    with conn.transaction():
        row=conn.execute("""SELECT id,digest,activo FROM orienta.usuarios
             WHERE login=%s FOR SHARE""",(username,)).fetchone()
        correct=verify(password,row[1] if row else "")
        if not row or not correct or not row[2]:
            raise PermissionError("Acceso denegado")
        return start_session(conn,row[0],terminal_id)

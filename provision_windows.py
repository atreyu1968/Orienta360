"""Provisionamiento local Windows DEMO, sin diálogos ni secretos en argumentos."""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import secrets
import tempfile
import shutil
from secure_demo import exclusive, create, open_checked
from autenticacion import bootstrap, authenticate, add_user, logout
from demo_cifrada import default_path

class Blob(C.Structure):
    _fields_ = [("cbData", W.DWORD), ("pbData", C.POINTER(C.c_ubyte))]

def protect(data, decrypt=False):
    if os.name != "nt":
        raise RuntimeError("DPAPI requiere Windows")
    src = (C.c_ubyte * len(data)).from_buffer_copy(data)
    inp = Blob(len(data), src)
    out = Blob()
    crypt = C.WinDLL("crypt32", use_last_error=True)
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes = [C.c_void_p]
    kernel.LocalFree.restype = C.c_void_p
    fn = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes = [C.POINTER(Blob), C.c_void_p, C.c_void_p, C.c_void_p,
                   C.c_void_p, W.DWORD, C.POINTER(Blob)]
    fn.restype = W.BOOL
    try:
        if not fn(C.byref(inp), None, None, None, None, 1, C.byref(out)):
            raise C.WinError(C.get_last_error())
        return C.string_at(out.pbData, out.cbData)
    finally:
        C.memset(src, 0, len(data))
        if out.pbData:
            C.memset(out.pbData, 0, out.cbData)
            kernel.LocalFree(out.pbData)

def credential_path(path):
    return path.parent / "inicio-demo.dpapi"

def read_initial(path):
    return json.loads(protect(credential_path(path).read_bytes(), True))

def verify_pair(stage, values):
    db = open_checked(stage, values["almacen"], upgrade=False)
    try:
        # Verificar en una copia para no modificar la base pendiente.
        rows = db.execute("SELECT login,rol FROM usuarios_demo ORDER BY login").fetchall()
        if rows != [("administrador","administrador"),("orientador","orientador")]:
            raise ValueError("Cuentas iniciales incompatibles")
        from autenticacion import derive
        import hmac
        for role in ("administrador","orientador"):
            salt,digest,rounds = db.execute("SELECT salt,digest,iterations FROM usuarios_demo WHERE login=?", (role,)).fetchone()
            if not hmac.compare_digest(derive(values[role],salt,rounds),digest):
                raise ValueError("Credenciales incompatibles")
    finally:
        db.close()

def pending_path(path):
    return path.parent / (path.name + ".provision-pending")

def resume_pending(path):
    pending = pending_path(path)
    stage, key = pending / "demo.db", pending / "initial.dpapi"
    target = credential_path(path)
    if not stage.is_file() or not key.is_file():
        raise RuntimeError("Provisionamiento incompleto: conservar para diagnóstico")
    encrypted = key.read_bytes()
    values = json.loads(protect(encrypted, True))
    verify_pair(stage, values)
    if target.exists():
        if target.read_bytes() != encrypted:
            raise ValueError("Credenciales existentes distintas")
    else:
        os.link(key, target)
    if not path.exists():
        os.link(stage, path)
    else:
        # Solo retirar el estado pendiente si es exactamente el archivo publicado.
        if not os.path.samefile(stage,path):
            raise FileExistsError("Almacén existente distinto")
    shutil.rmtree(pending)

def provision(path=None):
    if os.name != "nt":
        raise RuntimeError("Solo Windows")
    path = Path(path or default_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    with exclusive(path):
        pending = pending_path(path)
        if pending.exists():
            resume_pending(path)
            return "recovered"
        if path.exists():
            return "existing"
        target = credential_path(path)
        if target.exists():
            raise FileExistsError("Credenciales previas sin almacén: recuperación manual")
        values = {k: secrets.token_urlsafe(36) for k in ("almacen","administrador","orientador")}
        # Construir en privado y publicar el directorio completo mediante renombrado.
        with tempfile.TemporaryDirectory(dir=path.parent, prefix=".provision-") as tmp:
            ready = Path(tmp) / "ready"
            ready.mkdir()
            stage = ready / "demo.db"
            create(stage, values["almacen"])
            db = open_checked(stage, values["almacen"])
            try:
                bootstrap(db, "administrador", values["administrador"])
                s = authenticate(db, "administrador", values["administrador"])
                if s is None:
                    raise RuntimeError("Autenticación inicial fallida")
                try:
                    add_user(db, s, "orientador", values["orientador"], "orientador")
                finally:
                    logout(db, s)
            finally:
                db.close()
            encrypted = protect(json.dumps(values).encode("utf-8"))
            if json.loads(protect(encrypted, True)) != values:
                raise RuntimeError("Verificación DPAPI fallida")
            with (ready / "initial.dpapi").open("xb") as f:
                f.write(encrypted)
                f.flush()
                os.fsync(f.fileno())
            verify_pair(stage, values)
            ready.rename(pending)
        resume_pending(path)
    return "created"

def main():
    try:
        provision()
        return 0
    except Exception:
        return 1

"""Exportaciones de demostración en una carpeta local fija.
No sustituye ACL, cifrado del volumen ni políticas de sincronización del centro.
"""
import os
import re
import stat
from pathlib import Path
from uuid import uuid4

FORMATS={"pdf","docx","odt"}
def _check_components(path):
    # No resolver enlaces antes de comprobarlos; detectar junctions y reparse points.
    for p in (path,*path.parents):
        try: s=p.lstat()
        except FileNotFoundError: continue
        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&0x400:
            raise ValueError("No se permiten enlaces ni puntos de reanálisis.")
def _fixed_drive(path):
    if os.name=="nt":
        import ctypes
        if not path.drive or path.drive.startswith("\\"):
            raise ValueError("No se permiten destinos de red.")
        if ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor))!=3:
            raise ValueError("Se requiere una unidad local fija.")
def export_root():
    base=os.environ.get("LOCALAPPDATA")
    if os.name=="nt" and not base:raise ValueError("No se encuentra el directorio local del usuario.")
    root=Path(base or Path.home()/".local"/"share")/"Orienta360"/"exportaciones-demo"
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError("Directorio local no válido.")
    _fixed_drive(root)
    _check_components(root)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    _check_components(root)
    if not root.is_dir():raise ValueError("Directorio de exportación no disponible.")
    return root
def destination(path,fmt):
    if fmt not in FORMATS:raise ValueError("Formato no admitido.")
    root=export_root()
    p=Path(path)
    if not p.is_absolute() or ".." in p.parts or p.parent!=root:
        raise ValueError("Guarde únicamente en la carpeta local de exportaciones DEMO.")
    # Nombres neutros: no identificadores ni nombres de alumnos, ni rutas ADS de NTFS.
    if not re.fullmatch(r"DEMO-[A-Za-z0-9_-]{1,80}\."+fmt,p.name):
        raise ValueError("Use un nombre neutro DEMO-... con la extensión correspondiente.")
    _check_components(p)
    if p.exists():raise FileExistsError("El archivo ya existe. Elija otro nombre.")
    return p
def default_name(fmt):
    if fmt not in FORMATS:raise ValueError("Formato no admitido.")
    return "DEMO-"+uuid4().hex[:16]+"."+fmt
def write_export(path,fmt,payload):
    p=destination(path,fmt)
    if not isinstance(payload,bytes) or not payload:raise ValueError("Documento vacío o no válido.")
    # Crear sin sobrescribir. En caso de fallo eliminar solo el fichero recién creado.
    with p.open("xb") as f:
        try:
            if f.write(payload)!=len(payload):raise OSError("Escritura incompleta.")
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            f.close()
            p.unlink(missing_ok=True)
            raise
    return p

"""Almacén cifrado de demostración. Nunca utilizar expedientes reales."""
import os
import shutil
import tempfile
from pathlib import Path
from contextlib import contextmanager
from vault_demo import connect
from academic_demo import initialise_demo

VERSION=1
TABLES=("cursos_academicos","ensenanzas","grupos","alumnado","matriculas","intervenciones")

@contextmanager
def exclusive(path):
    path=Path(path).resolve()
    lock=path.with_name(path.name+".lock")
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        os.write(fd,str(os.getpid()).encode("ascii"))
        yield path
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)

def init_security(db):
    with db:
        db.execute("CREATE TABLE demo_meta (version INTEGER NOT NULL, purpose TEXT NOT NULL)")
        db.execute("INSERT INTO demo_meta VALUES (?,?)",(VERSION,"ORIENTA360_DEMO"))
        db.execute("""CREATE TABLE audit_demo (
          id INTEGER PRIMARY KEY, fecha TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
          evento TEXT NOT NULL, tabla TEXT, registro_id INTEGER)""")
        for table in TABLES:
            for op,ref in (("INSERT","NEW"),("UPDATE","NEW"),("DELETE","OLD")):
                db.execute(f"""CREATE TRIGGER audit_{table}_{op} AFTER {op} ON {table}
                BEGIN INSERT INTO audit_demo(evento,tabla,registro_id) VALUES ('{op}','{table}',{ref}.id); END""")

def validate(db):
    if db.execute("SELECT version,purpose FROM demo_meta").fetchall()!=[(VERSION,"ORIENTA360_DEMO")]:
        raise ValueError("No es un almacén de demostración compatible.")
    if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise ValueError("Integridad incorrecta.")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Referencias incorrectas.")

def open_checked(path,password):
    if not Path(path).is_file():
        raise FileNotFoundError("No existe el almacén.")
    db=connect(path,password)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        validate(db)
        return db
    except Exception:
        db.close()
        raise

def create(path,password):
    path=Path(path)
    if path.exists():
        raise FileExistsError("El almacén ya existe.")
    # Crear en un directorio temporal del mismo volumen y publicar solo tras validar.
    with tempfile.TemporaryDirectory(dir=path.parent,prefix=".orienta-demo-") as tmp:
        staged=Path(tmp)/"new.db"
        db=connect(staged,password)
        try:
            db.execute("PRAGMA journal_mode=DELETE")
            db.execute("PRAGMA synchronous=FULL")
            initialise_demo(db)
            init_security(db)
            validate(db)
        finally:
            db.close()
        # El llamador mantiene el bloqueo exclusivo; no sobrescribir archivos existentes.
        with path.open("xb") as dst, staged.open("rb") as src:
            try:
                shutil.copyfileobj(src,dst)
                dst.flush()
                os.fsync(dst.fileno())
            except Exception:
                dst.close()
                path.unlink(missing_ok=True)
                raise

def event(db,name):
    with db:
        db.execute("INSERT INTO audit_demo(evento) VALUES (?)",(name,))

def ensure_quiet(path):
    for suffix in ("-wal","-shm","-journal"):
        if Path(str(path)+suffix).exists():
            raise RuntimeError("Hay archivos auxiliares de SQLite. No copiar; revisar el cierre.")

def copy_checked(source,destination,password):
    """Copia cifrada con el mismo secreto, nunca sobrescribe. Ambas rutas bloqueadas."""
    src,dst=Path(source).resolve(),Path(destination).resolve()
    if src==dst:
        raise ValueError("Origen y destino deben ser distintos.")
    if not src.is_file():
        raise FileNotFoundError("Origen inexistente.")
    if dst.exists():
        raise FileExistsError("Destino existente.")
    with exclusive(src),exclusive(dst):
        db=open_checked(src,password)
        db.close()
        ensure_quiet(src)
        with tempfile.TemporaryDirectory(dir=dst.parent,prefix=".orienta-copia-") as tmp:
            stage=Path(tmp)/"copy.db"
            shutil.copyfile(src,stage)
            check=open_checked(stage,password)
            check.close()
            ensure_quiet(stage)
            with dst.open("xb") as out,stage.open("rb") as inp:
                try:
                    shutil.copyfileobj(inp,out)
                    out.flush()
                    os.fsync(out.fileno())
                except Exception:
                    out.close()
                    dst.unlink(missing_ok=True)
                    raise

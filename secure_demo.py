"""Almacén cifrado de demostración. Nunca utilizar expedientes reales."""
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from contextlib import contextmanager
from vault_demo import connect
from academic_demo import initialise_demo
from expediente import install as install_expediente, NEW_TABLES

from solicitudes import install as install_solicitudes, TABLES as REQUEST_TABLES

from informes import install as install_informes, TABLES as REPORT_TABLES

from configuracion import install as install_config, TABLES as CONFIG_TABLES

from diversidad import install as install_diversidad, TABLES as DIVERSITY_TABLES

from agenda import install as install_agenda, TABLES as AGENDA_TABLES

from institucional import install as install_institutional, TABLES as INSTITUTIONAL_TABLES

from autenticacion import install as install_auth, TABLES as AUTH_TABLES

from permisos import install as install_permissions, prepare, install_triggers, TABLES as PERMISSION_TABLES

from neae import install as install_neae, TABLES as NEAE_TABLES

from protocolos import install as install_protocolos, TABLES as PROTOCOL_TABLES

from asistencia import install as install_asistencia, TABLES as ATTENDANCE_TABLES

from vocacion import install as install_vocacion, TABLES as GUIDANCE_TABLES

from tutoria import install as install_tutoria, TABLES as TUTOR_TABLES

VERSION=15
BASE_TABLES=("cursos_academicos","ensenanzas","grupos","alumnado","matriculas","intervenciones")
TABLES=BASE_TABLES+NEW_TABLES+REQUEST_TABLES+REPORT_TABLES+CONFIG_TABLES+DIVERSITY_TABLES+AGENDA_TABLES+INSTITUTIONAL_TABLES+AUTH_TABLES+NEAE_TABLES+PROTOCOL_TABLES+ATTENDANCE_TABLES+GUIDANCE_TABLES+TUTOR_TABLES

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
        audit_tables(db,TABLES)

def audit_tables(db,tables):
    for table in tables:
        for op,ref in (("INSERT","NEW"),("UPDATE","NEW"),("DELETE","OLD")):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS audit_{table}_{op} AFTER {op} ON {table}
            BEGIN INSERT INTO audit_demo(evento,tabla,registro_id) VALUES ('{op}','{table}',{ref}.id); END""")

def validate(db,allow_legacy=False):
    meta=db.execute("SELECT version,purpose FROM demo_meta").fetchall()
    if meta!=[(VERSION,"ORIENTA360_DEMO")] and not (allow_legacy and meta in ([(1,"ORIENTA360_DEMO")],[(2,"ORIENTA360_DEMO")],[(3,"ORIENTA360_DEMO")],[(4,"ORIENTA360_DEMO")],[(5,"ORIENTA360_DEMO")],[(6,"ORIENTA360_DEMO")],[(7,"ORIENTA360_DEMO")],[(8,"ORIENTA360_DEMO")],[(9,"ORIENTA360_DEMO")],[(10,"ORIENTA360_DEMO")],[(11,"ORIENTA360_DEMO")],[(12,"ORIENTA360_DEMO")],[(13,"ORIENTA360_DEMO")],[(14,"ORIENTA360_DEMO")])):
        raise ValueError("No es un almacén de demostración compatible.")
    version=meta[0][0]
    required=BASE_TABLES+(NEW_TABLES if version>=2 else ())+(REQUEST_TABLES if version>=3 else ())+(REPORT_TABLES if version>=4 else ())+(CONFIG_TABLES if version>=5 else ())+(DIVERSITY_TABLES if version>=6 else ())+(AGENDA_TABLES if version>=7 else ())+(INSTITUTIONAL_TABLES if version>=8 else ())+(AUTH_TABLES if version>=9 else ())+(PERMISSION_TABLES if version>=10 else ())+(NEAE_TABLES if version>=11 else ())+(PROTOCOL_TABLES if version>=12 else ())+(ATTENDANCE_TABLES if version>=13 else ())+(GUIDANCE_TABLES if version>=14 else ())+(TUTOR_TABLES if version>=15 else ())
    for table in required:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():
            raise ValueError("Esquema incompleto.")
    if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise ValueError("Integridad incorrecta.")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Referencias incorrectas.")

def migrate(db):
    validate(db,allow_legacy=True)
    if db.execute("SELECT version FROM demo_meta").fetchone()[0]==VERSION:
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        previous=db.execute("SELECT version FROM demo_meta").fetchone()[0]
        if previous==1:
            install_expediente(db)
            audit_tables(db,NEW_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V2')")
        if previous<3:
            install_solicitudes(db)
            audit_tables(db,REQUEST_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V3')")
        if previous<4:
            install_informes(db)
            audit_tables(db,REPORT_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V4')")
        if previous<5:
            install_config(db)
            audit_tables(db,CONFIG_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V5')")
        if previous<6:
            install_diversidad(db)
            audit_tables(db,DIVERSITY_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V6')")
        if previous<7:
            install_agenda(db)
            audit_tables(db,AGENDA_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V7')")
        if previous<8:
            install_institutional(db)
            audit_tables(db,INSTITUTIONAL_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V8')")
        if previous<9:
            install_auth(db)
            audit_tables(db,AUTH_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V9')")
        if previous<10:
            install_permissions(db)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V10')")
        if previous<11:
            install_neae(db)
            audit_tables(db,NEAE_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V11')")
        if previous<12:
            install_protocolos(db)
            audit_tables(db,PROTOCOL_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V12')")
        if previous<13:
            install_asistencia(db)
            audit_tables(db,ATTENDANCE_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V13')")
        if previous<14:
            install_vocacion(db)
            audit_tables(db,GUIDANCE_TABLES)
            db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V14')")
        install_tutoria(db)
        audit_tables(db,TUTOR_TABLES)
        install_triggers(db)
        db.execute("UPDATE demo_meta SET version=?",(VERSION,))
        db.execute("INSERT INTO audit_demo(evento) VALUES ('MIGRACION_V15')")
        validate(db)

def backup_before_migration(path,password,previous):
    """Conservar una copia cifrada verificada antes de modificar el esquema."""
    ensure_quiet(path)
    folder=path.parent/"copias-migracion"
    folder.mkdir(exist_ok=True)
    dest=folder/f"pre-v{previous}-{uuid.uuid4().hex}.db"
    try:
        with dest.open("xb") as out,path.open("rb") as src:
            shutil.copyfileobj(src,out)
            out.flush()
            os.fsync(out.fileno())
        check=open_checked(dest,password,upgrade=False)
        try:
            if check.execute("SELECT version FROM demo_meta").fetchone()[0]!=previous:
                raise ValueError("Version de copia inesperada")
        finally:
            check.close()
        ensure_quiet(dest)
    except Exception:
        dest.unlink(missing_ok=True)
        raise
    return dest

def open_migration_after_backup(path,password):
    db=open_checked(path,password,upgrade=False)
    try:
        migrate(db)
        return db
    except Exception:
        db.close()
        raise

def open_checked(path,password,upgrade=True):
    if not Path(path).is_file():
        raise FileNotFoundError("No existe el almacén.")
    db=connect(path,password)
    try:
        prepare(db)
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        if upgrade:
            validate(db,allow_legacy=True)
            previous=db.execute("SELECT version FROM demo_meta").fetchone()[0]
            if previous != VERSION:
                # El llamador debe mantener el bloqueo exclusivo durante toda la apertura.
                db.close()
                backup_before_migration(Path(path),password,previous)
                return open_migration_after_backup(path,password)
            migrate(db)
        else:
            validate(db,allow_legacy=True)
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
            prepare(db)
            with db:
                install_permissions(db)
                install_triggers(db)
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

def copy_checked(source,destination,password,authorize=None,authorize_stage=False):
    """Copia cifrada con el mismo secreto, nunca sobrescribe. Ambas rutas bloqueadas."""
    src,dst=Path(source).resolve(),Path(destination).resolve()
    if src==dst:
        raise ValueError("Origen y destino deben ser distintos.")
    if not src.is_file():
        raise FileNotFoundError("Origen inexistente.")
    if dst.exists():
        raise FileExistsError("Destino existente.")
    with exclusive(src),exclusive(dst):
        ensure_quiet(src)
        if not authorize_stage:
            db=open_checked(src,password,upgrade=False)
            try:
                if authorize is not None: authorize(db)
            finally: db.close()
            ensure_quiet(src)
        with tempfile.TemporaryDirectory(dir=dst.parent,prefix=".orienta-copia-") as tmp:
            stage=Path(tmp)/"copy.db"
            shutil.copyfile(src,stage)
            check=open_checked(stage,password,upgrade=False)
            try:
                if authorize_stage and authorize is not None:
                    authorize(check)
                validate(check,allow_legacy=True)
            finally: check.close()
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

"""Banco de pruebas SQLCipher. SOLO datos sintéticos. No habilita expedientes reales."""
import getpass
import tempfile
from pathlib import Path
import sqlite3

def connect(path, password):
    if len(password) < 16 or "\x00" in password:
        raise ValueError("Se requiere una frase de paso de al menos 16 caracteres sin NUL.")
    from sqlcipher3 import dbapi2 as cipher
    db = cipher.connect(str(path))
    try:
        # Literal SQL escapado; SQLCipher deriva la clave con su KDF y sal propios.
        escaped = password.replace("'", "''")
        db.execute("PRAGMA key = '" + escaped + "'")
        version = db.execute("PRAGMA cipher_version").fetchone()
        if not version or not version[0]:
            raise RuntimeError("Motor de cifrado no disponible; operación rechazada.")
        db.execute("PRAGMA temp_store = MEMORY")
        db.execute("SELECT count(*) FROM sqlite_master").fetchone()
        return db
    except Exception:
        db.close()
        raise

def run(password):
    marker = "ORIENTA360_FICTICIO_0001"
    with tempfile.TemporaryDirectory(prefix="orienta360-demo-") as directory:
        path = Path(directory) / "prueba.db"
        db = connect(path, password)
        try:
            db.execute("CREATE TABLE prueba (texto TEXT NOT NULL)")
            db.execute("INSERT INTO prueba VALUES (?)", (marker,))
            db.commit()
            version = db.execute("PRAGMA cipher_version").fetchone()[0]
        finally:
            db.close()
        assert not path.read_bytes().startswith(b"SQLite format 3")
        assert marker.encode() not in path.read_bytes()
        db = connect(path, password)
        try:
            assert db.execute("SELECT texto FROM prueba").fetchone()[0] == marker
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        finally:
            db.close()
        try:
            db = connect(path, password+"-incorrecta")
        except Exception as exc:
            from sqlcipher3 import dbapi2 as cipher
            if not isinstance(exc, cipher.DatabaseError):
                raise
        else:
            db.close()
            raise AssertionError("La clave incorrecta no fue rechazada")
        plain = sqlite3.connect(str(path))
        try:
            try:
                plain.execute("SELECT * FROM prueba").fetchone()
            except sqlite3.DatabaseError:
                pass
            else:
                raise AssertionError("Lectura con SQLite ordinario no rechazada")
        finally:
            plain.close()
        return version

if __name__ == "__main__":
    print("PRUEBA TEMPORAL: no introducir información de alumnado.")
    password = getpass.getpass("Frase de paso de prueba (16 caracteres mínimo): ")
    print("SQLCipher", run(password), ": pruebas superadas.")

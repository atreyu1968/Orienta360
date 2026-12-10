import tempfile
import unittest
from pathlib import Path
from secure_demo import exclusive, create, open_checked, copy_checked, event
from academic_admin import create_year
from academic_demo import parse_csv, preview, apply_import, DEMO_CSV

SECRET="Frase de prueba ficticia 2026"
class SecureTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"test.db"
        with exclusive(self.path):
            create(self.path,SECRET)
    def test_persistence_audit(self):
        with exclusive(self.path):
            db=open_checked(self.path,SECRET)
            try:
                event(db,"SESION_ABIERTA")
                create_year(db,2028,1)
                rows=parse_csv(DEMO_CSV.encode())
                apply_import(db,rows,2,"2026-09-10",preview(db,rows,2,"2026-09-10"))
            finally:
                db.close()
        db=open_checked(self.path,SECRET)
        try:
            self.assertEqual(db.execute("SELECT count(*) FROM alumnado").fetchone()[0],3)
            self.assertEqual(db.execute("SELECT count(*) FROM cursos_academicos").fetchone()[0],3)
            self.assertEqual(db.execute("SELECT count(*) FROM audit_demo WHERE tabla='alumnado' AND evento='INSERT'").fetchone()[0],2)
        finally:
            db.close()
        data=self.path.read_bytes()
        self.assertFalse(data.startswith(b"SQLite format 3"))
        self.assertNotIn(b"FICTICIO DOS",data)
    def test_wrong_password(self):
        from sqlcipher3 import dbapi2 as cipher
        with self.assertRaises(cipher.DatabaseError):
            open_checked(self.path,SECRET+"incorrecta")
    def test_copy_and_restore(self):
        backup=self.path.with_name("backup.db")
        restored=self.path.with_name("restore.db")
        copy_checked(self.path,backup,SECRET)
        copy_checked(backup,restored,SECRET)
        db=open_checked(restored,SECRET)
        try:
            self.assertEqual(db.execute("SELECT count(*) FROM alumnado").fetchone()[0],1)
        finally:
            db.close()
        with self.assertRaises(FileExistsError):
            copy_checked(self.path,backup,SECRET)
    def test_exclusive(self):
        with exclusive(self.path):
            with self.assertRaises(FileExistsError):
                with exclusive(self.path):
                    self.fail("Se permitió una segunda sesión.")
    def test_no_overwrite(self):
        with exclusive(self.path):
            with self.assertRaises(FileExistsError):
                create(self.path,SECRET)
    def test_reject_sidecar(self):
        # Un bloqueo evita copiar mientras la aplicación está abierta.
        with exclusive(self.path):
            with self.assertRaises(FileExistsError):
                copy_checked(self.path,self.path.with_name("backup.db"),SECRET)

if __name__=="__main__":
    unittest.main()

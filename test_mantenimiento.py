import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import sqlite3
from autenticacion import install,bootstrap,authenticate,add_user,logout
from mantenimiento import admin_authorization,maintenance
from secure_demo import create,exclusive,open_checked
ADMIN="Frase de administrador ficticia"
USER="Frase de orientador ficticia"
VAULT="Frase del almacén ficticio"

class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        install(self.db)
        self.db.commit()
    def init(self):
        bootstrap(self.db,"admin-demo",ADMIN)
        s=authenticate(self.db,"admin-demo",ADMIN)
        add_user(self.db,s,"orientador-demo",USER,"orientador")
        logout(self.db,s)
    def test_uninitialized_denied(self):
        with self.assertRaises(PermissionError):
            admin_authorization(self.db,"admin-demo",ADMIN,"COPIA_DEMO")
    def test_administrator_allowed_and_logged_out(self):
        self.init()
        admin_authorization(self.db,"admin-demo",ADMIN,"COPIA_DEMO")
        self.assertEqual(self.db.execute("SELECT count(*) FROM auth_eventos_demo WHERE evento='COPIA_DEMO'").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM sesiones_demo WHERE cierre IS NULL").fetchone()[0],0)
    def test_orientador_denied(self):
        self.init()
        with self.assertRaises(PermissionError):
            admin_authorization(self.db,"orientador-demo",USER,"COPIA_DEMO")
        self.assertEqual(self.db.execute("SELECT count(*) FROM auth_eventos_demo WHERE evento='COPIA_DEMO'").fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM sesiones_demo WHERE cierre IS NULL").fetchone()[0],0)
    def test_wrong_password(self):
        self.init()
        with self.assertRaises(PermissionError):
            admin_authorization(self.db,"admin-demo","Incorrecta","COPIA_DEMO")
    def test_restore_authorization_on_stage(self):
        with patch("mantenimiento.copy_checked") as copy:
            maintenance("source.db","dest.db",VAULT,"admin-demo",ADMIN,restore=True)
            self.assertTrue(copy.call_args.kwargs["authorize_stage"])
            self.assertTrue(callable(copy.call_args.kwargs["authorize"]))
    def test_backup_authorization_on_source(self):
        with patch("mantenimiento.copy_checked") as copy:
            maintenance("source.db","dest.db",VAULT,"admin-demo",ADMIN)
            self.assertFalse(copy.call_args.kwargs["authorize_stage"])

class EncryptedMaintenanceTests(unittest.TestCase):
    def test_copy_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,backup,restored=(Path(tmp)/n for n in ("source.db","backup.db","restored.db"))
            with exclusive(src):
                create(src,VAULT)
                db=open_checked(src,VAULT)
                try: bootstrap(db,"admin-demo",ADMIN)
                finally: db.close()
            with self.assertRaises(PermissionError):
                maintenance(src,backup,VAULT,"admin-demo","Incorrecta")
            self.assertFalse(backup.exists())
            maintenance(src,backup,VAULT,"admin-demo",ADMIN)
            original=backup.read_bytes()
            maintenance(backup,restored,VAULT,"admin-demo",ADMIN,restore=True)
            self.assertEqual(backup.read_bytes(),original)
            self.assertFalse(restored.read_bytes().startswith(b"SQLite format 3"))
            db=open_checked(restored,VAULT)
            try:
                self.assertEqual(db.execute("SELECT count(*) FROM auth_eventos_demo WHERE evento='RESTAURACION_DEMO'").fetchone()[0],1)
                self.assertEqual(db.execute("SELECT cial FROM alumnado").fetchone()[0],"Z00Z00001Z")
            finally: db.close()
            with self.assertRaises(FileExistsError):
                maintenance(backup,restored,VAULT,"admin-demo",ADMIN,restore=True)
            self.assertEqual(backup.read_bytes(),original)

if __name__=="__main__":
    unittest.main()

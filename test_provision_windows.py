"""Pruebas de provisionamiento: exclusivamente almacenes temporales ficticios."""
import os
from pathlib import Path
import tempfile
import unittest
from provision_windows import provision, read_initial, credential_path, protect
from secure_demo import open_checked
from autenticacion import authenticate, logout

@unittest.skipUnless(os.name == "nt", "DPAPI solo disponible en Windows")
class ProvisionTests(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(protect(protect(b"demo"), True), b"demo")

    def test_create_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.db"
            self.assertEqual(provision(path), "created")
            values = read_initial(path)
            self.assertEqual(len(set(values.values())), 3)
            db = open_checked(path, values["almacen"])
            try:
                for role in ("administrador", "orientador"):
                    session = authenticate(db, role, values[role])
                    self.assertIsNotNone(session)
                    self.assertEqual(session.role, role)
                    logout(db, session)
            finally:
                db.close()
            before = path.read_bytes()
            credential = credential_path(path).read_bytes()
            self.assertEqual(provision(path), "existing")
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(credential_path(path).read_bytes(), credential)

    def test_existing_unmanaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.db"
            path.write_bytes(b"existing")
            self.assertEqual(provision(path), "existing")
            self.assertEqual(path.read_bytes(), b"existing")
            self.assertFalse(credential_path(path).exists())

    def test_orphan_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.db"
            credential_path(path).write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                provision(path)
            self.assertFalse(path.exists())

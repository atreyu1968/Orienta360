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

    def test_resume_after_publication_interrupted(self):
        from unittest.mock import patch
        from provision_windows import pending_path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.db"
            link = os.link
            def interrupted(src, dst):
                if Path(dst) == path:
                    raise OSError("Interrupcion simulada")
                return link(src, dst)
            with patch("provision_windows.os.link", side_effect=interrupted):
                with self.assertRaises(OSError):
                    provision(path)
            self.assertTrue(pending_path(path).is_dir())
            self.assertFalse(path.exists())
            before = credential_path(path).read_bytes()
            self.assertEqual(provision(path), "recovered")
            self.assertTrue(path.is_file())
            self.assertFalse(pending_path(path).exists())
            self.assertEqual(credential_path(path).read_bytes(), before)
            db = open_checked(path, read_initial(path)["almacen"])
            db.close()

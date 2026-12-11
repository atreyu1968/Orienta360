"""Pruebas PKI y preparación inicial sobre PostgreSQL desechable."""
import os
import tempfile
import unittest
import uuid
import json
from pathlib import Path
from pki import create_ca, issue_server, create_terminal_request, issue_terminal
from cryptography import x509
from cryptography.x509.oid import ExtendedKeyUsageOID

class PKITests(unittest.TestCase):
    def test_terminal_identity(self):
        k,ca=create_ca()
        uid=uuid.uuid4()
        _,csr=create_terminal_request(uid)
        cert=issue_terminal(k,ca,uid,csr)
        cert.verify_directly_issued_by(ca)
        self.assertIn(ExtendedKeyUsageOID.CLIENT_AUTH,cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value)
        with self.assertRaises(PermissionError):
            issue_terminal(k,ca,uuid.uuid4(),csr)
    def test_server_identity(self):
        k,ca=create_ca()
        _,cert=issue_server(k,ca,"localhost",["127.0.0.1"])
        cert.verify_directly_issued_by(ca)
        self.assertEqual(cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName),["localhost"])

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class BootstrapTests(unittest.TestCase):
    def test_prepare(self):
        from bootstrap_server import prepare
        import psycopg
        from psycopg.conninfo import make_conninfo
        from auth import login
        from operations import end_session
        dsn=os.environ["ORIENTA_TEST_DSN"]
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"server"
            prepare(dsn,dest,"localhost",["127.0.0.1"])
            initial=json.loads((dest/"initial.json").read_text())
            service=make_conninfo(dsn,user=initial["db_role"],password=initial["db_password"])
            with psycopg.connect(service,autocommit=True) as db:
                self.assertFalse(db.execute("SELECT rolsuper FROM pg_roles WHERE rolname=current_user").fetchone()[0])
                t=uuid.UUID(initial["terminal"])
                token=login(db,"orientador",initial["users"]["orientador"],t)
                end_session(db,token,t)
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    db.execute("DELETE FROM orienta.usuarios")
            with self.assertRaises(FileExistsError):
                prepare(dsn,dest,"localhost")

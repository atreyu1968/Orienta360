"""Pruebas de incorporación de terminales sintéticos."""
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from pki import create_ca, issue_terminal, cert_pem, create_terminal_request
from enrollment import create_request, approve_request, finish_request, fingerprint

class EnrollmentTests(unittest.TestCase):
    def test_local_identity_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"terminal"
            uid,sha=create_request(dest)
            csr=(dest/"terminal.csr").read_bytes()
            self.assertEqual(sha,fingerprint(csr))
            k,ca=create_ca()
            ca_pem=cert_pem(ca)
            cert=cert_pem(issue_terminal(k,ca,uid,csr))
            with self.assertRaises(PermissionError):
                finish_request(dest,cert,ca_pem,"0"*64)
            self.assertFalse((dest/"terminal.pem").exists())
            _,other_csr=create_terminal_request(uid)
            wrong=cert_pem(issue_terminal(k,ca,uid,other_csr))
            with self.assertRaises(PermissionError):
                finish_request(dest,wrong,ca_pem,fingerprint(ca_pem))
            self.assertEqual(finish_request(dest,cert,ca_pem,fingerprint(ca_pem)),uid)
            self.assertEqual(finish_request(dest,cert,ca_pem,fingerprint(ca_pem)),uid)
            self.assertEqual((dest/"terminal.pem").read_bytes(),cert)
            with self.assertRaises(FileExistsError):
                create_request(dest)

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class DatabaseEnrollmentTests(unittest.TestCase):
    def test_registration(self):
        import psycopg
        with tempfile.TemporaryDirectory() as tmp, psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            dest=Path(tmp)/"terminal"
            uid,sha=create_request(dest)
            csr=(dest/"terminal.csr").read_bytes()
            k,ca=create_ca()
            with self.assertRaises(PermissionError):
                approve_request(db,k,ca,csr,uid,"0"*64,"DEMO")
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.terminales").fetchone()[0],0)
            cert=approve_request(db,k,ca,csr,uid,sha,"DEMO")
            self.assertEqual(finish_request(dest,cert,cert_pem(ca),fingerprint(cert_pem(ca))),uid)
            self.assertTrue(db.execute("SELECT autorizado FROM orienta.terminales WHERE id=%s",(uid,)).fetchone()[0])
            with self.assertRaises(psycopg.errors.UniqueViolation):
                approve_request(db,k,ca,csr,uid,sha,"DEMO")
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.terminales").fetchone()[0],1)

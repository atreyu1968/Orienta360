"""Pruebas del intercambio de archivos públicos, solo datos ficticios."""
import json
import os
from pathlib import Path
import tempfile
import unittest
import uuid
from enrollment import create_request, fingerprint
from enrollment_exchange import export_request, approve_file, import_response, load_public, server_url
from pki import create_ca, cert_pem

class ExchangeTests(unittest.TestCase):
    def test_format(self):
        for url in ("http://localhost:8443","https://localhost:5432","https://a:b@localhost:8443","https://localhost:8443/x"):
            with self.assertRaises(ValueError):
                server_url(url)
        self.assertEqual(server_url("https://localhost:8443/"),"https://localhost:8443")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"
            p.write_bytes(b"x"*32769)
            with self.assertRaises(ValueError):
                load_public(p,("version",))

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class DatabaseExchangeTests(unittest.TestCase):
    def test_roundtrip(self):
        import psycopg
        with tempfile.TemporaryDirectory() as tmp, psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            root=Path(tmp)
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            dest=root/"terminal"
            uid,sha=create_request(dest)
            req=root/"request.json"
            res=root/"response.json"
            self.assertEqual(export_request(dest,req),(str(uid),sha))
            self.assertEqual(set(json.loads(req.read_text())),{"version","id","csr"})
            k,ca=create_ca()
            url="https://localhost:8443"
            with self.assertRaises(PermissionError):
                approve_file(db,k,ca,req,res,str(uuid.uuid4()),sha,"DEMO",url)
            with self.assertRaises(PermissionError):
                approve_file(db,k,ca,req,res,str(uid),"0"*64,"DEMO",url)
            self.assertFalse(res.exists())
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.terminales").fetchone()[0],0)
            ca_sha=approve_file(db,k,ca,req,res,str(uid),sha,"DEMO",url)
            self.assertEqual(ca_sha,fingerprint(cert_pem(ca)))
            self.assertNotIn("PRIVATE KEY",res.read_text())
            with self.assertRaises(PermissionError):
                import_response(dest,res,"0"*64,url)
            with self.assertRaises(PermissionError):
                import_response(dest,res,ca_sha,"https://otro:8443")
            self.assertFalse((dest/"connection.json").exists())
            self.assertEqual(import_response(dest,res,ca_sha,url),uid)
            self.assertEqual(import_response(dest,res,ca_sha,url),uid)
            self.assertEqual(json.loads((dest/"connection.json").read_text())["url"],url)
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.terminales").fetchone()[0],1)
            with self.assertRaises(FileExistsError):
                approve_file(db,k,ca,req,res,str(uid),sha,"DEMO",url)
            from terminal_admin import list_terminals, revoke_terminal
            from auth import password_digest
            from operations import start_session, authorize
            user=db.execute("INSERT INTO orienta.usuarios(login,rol,digest) VALUES (%s,%s,%s) RETURNING id",("orientador","orientador",password_digest("Ficticio-demo-123"))).fetchone()[0]
            token=start_session(db,user,uid)
            with db.transaction():
                self.assertEqual(authorize(db,token,uid)[0],user)
            self.assertEqual(list_terminals(db),[(uid,"DEMO",True)])
            self.assertTrue(revoke_terminal(db,uid))
            self.assertFalse(revoke_terminal(db,uid))
            self.assertEqual(list_terminals(db),[(uid,"DEMO",False)])
            with self.assertRaises(PermissionError), db.transaction():
                authorize(db,token,uid)
            with self.assertRaises(PermissionError):
                start_session(db,user,uid)
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.auditoria WHERE terminal_id=%s AND accion='REVOCACION_TERMINAL_LOCAL'",(uid,)).fetchone()[0],1)

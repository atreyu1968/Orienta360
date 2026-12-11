"""Prueba de permisos por profesional en PostgreSQL desechable."""
import os
import unittest
from pathlib import Path
import uuid
from user_admin import create_user, list_users, disable_user, list_access, set_access
from auth import login
from operations import read_report, update_report

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class UserAdminTests(unittest.TestCase):
    def test_access_lifecycle(self):
        import psycopg
        with psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            a,pa=create_user(db,"orientador.a")
            b,pb=create_user(db,"orientador.b")
            self.assertNotEqual(pa,pb)
            self.assertEqual(len(list_users(db)),2)
            with self.assertRaises(ValueError):
                create_user(db,"otro.admin","administrador")
            terminal=uuid.uuid4()
            db.execute("INSERT INTO orienta.terminales VALUES (%s,'DEMO',true)",(terminal,))
            student=db.execute("INSERT INTO orienta.alumnado(cial,nombre,apellidos) VALUES ('Z00Z12345A','FICTICIO 1','PRUEBA') RETURNING id").fetchone()[0]
            course=db.execute("INSERT INTO orienta.cursos_academicos(inicio) VALUES (2026) RETURNING id").fetchone()[0]
            report=db.execute("INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo) VALUES (%s,%s,%s,'DEMO') RETURNING id",(student,course,a)).fetchone()[0]
            ta=login(db,"orientador.a",pa,terminal)
            tb=login(db,"orientador.b",pb,terminal)
            with self.assertRaises(PermissionError):
                read_report(db,ta,terminal,report)
            set_access(db,a,student,"lectura")
            self.assertFalse(list_access(db,a)[0][3])
            self.assertEqual(read_report(db,ta,terminal,report)[0],report)
            with self.assertRaises(PermissionError):
                update_report(db,ta,terminal,report,1,{"demo":"A"})
            with self.assertRaises(PermissionError):
                read_report(db,tb,terminal,report)
            set_access(db,a,student,"edicion")
            self.assertEqual(update_report(db,ta,terminal,report,1,{"demo":"A"}),2)
            set_access(db,a,student,"ninguno")
            with self.assertRaises(PermissionError):
                read_report(db,ta,terminal,report)
            set_access(db,b,student,"edicion")
            self.assertTrue(disable_user(db,b))
            self.assertFalse(disable_user(db,b))
            with self.assertRaises(PermissionError):
                read_report(db,tb,terminal,report)
            with self.assertRaises(PermissionError):
                login(db,"orientador.b",pb,terminal)

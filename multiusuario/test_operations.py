"""Integración PostgreSQL en una base desechable y vacía, exclusivamente CI."""
import os
import uuid
import unittest
from pathlib import Path
import psycopg
from operations import start_session, read_report, update_report, end_session, Conflict, report_history

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"), "Sin PostgreSQL de prueba")
class ConcurrentTests(unittest.TestCase):
    def test_sessions_and_conflict(self):
        dsn=os.environ["ORIENTA_TEST_DSN"]
        with psycopg.connect(dsn,autocommit=True) as a, psycopg.connect(dsn,autocommit=True) as b:
            a.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            ids=[]
            terminals=[uuid.uuid4(),uuid.uuid4()]
            for i,t in enumerate(terminals):
                ids.append(a.execute("INSERT INTO orienta.usuarios(login,rol,digest) VALUES (%s,'orientador','synthetic') RETURNING id",(f"demo{i}",)).fetchone()[0])
                a.execute("INSERT INTO orienta.terminales VALUES (%s,%s,true)",(t,f"DEMO-{i}"))
            student=a.execute("INSERT INTO orienta.alumnado(nombre,apellidos) VALUES ('FICTICIO','PRUEBA') RETURNING id").fetchone()[0]
            year=a.execute("INSERT INTO orienta.cursos_academicos(inicio) VALUES (2026) RETURNING id").fetchone()[0]
            report=a.execute("INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo) VALUES (%s,%s,%s,'DEMO') RETURNING id",(student,year,ids[0])).fetchone()[0]
            for uid in ids:
                a.execute("INSERT INTO orienta.acceso_expediente VALUES (%s,%s,true)",(uid,student))
            ta=start_session(a,ids[0],terminals[0])
            tb=start_session(b,ids[1],terminals[1])
            self.assertEqual(read_report(a,ta,terminals[0],report)[3],1)
            self.assertEqual(read_report(b,tb,terminals[1],report)[3],1)
            self.assertEqual(update_report(a,ta,terminals[0],report,1,{"demo":"A"}),2)
            with self.assertRaises(Conflict):
                update_report(b,tb,terminals[1],report,1,{"demo":"B"})
            self.assertEqual(read_report(b,tb,terminals[1],report)[2],{"demo":"A"})
            history=report_history(b,tb,terminals[1],report)["items"]
            self.assertEqual([x["revision"] for x in history],[1,2])
            self.assertEqual(history[0]["contenido"],{})
            self.assertEqual(history[1]["contenido"],{"demo":"A"})
            self.assertEqual(history[1]["editor"],"demo0")
            a.execute("UPDATE orienta.cursos_academicos SET estado='cerrado' WHERE id=%s",(year,))
            with self.assertRaises(Conflict):
                update_report(b,tb,terminals[1],report,2,{"demo":"C"})
            self.assertEqual(read_report(b,tb,terminals[1],report)[2],{"demo":"A"})
            end_session(a,ta,terminals[0])
            with self.assertRaises(PermissionError):
                read_report(a,ta,terminals[0],report)
            self.assertEqual(read_report(b,tb,terminals[1],report)[3],2)
            a.execute("UPDATE orienta.acceso_expediente SET editar=false WHERE usuario_id=%s",(ids[1],))
            with self.assertRaises(PermissionError):
                update_report(b,tb,terminals[1],report,2,{"demo":"B"})
            a.execute("UPDATE orienta.terminales SET autorizado=false WHERE id=%s",(terminals[1],))
            with self.assertRaises(PermissionError):
                read_report(b,tb,terminals[1],report)
            with self.assertRaises(PermissionError):
                report_history(b,tb,terminals[1],report)

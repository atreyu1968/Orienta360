"""Prueba de importación CSV transaccional DEMO."""
import os
import unittest
from pathlib import Path
from academic_csv import parse_csv,import_group
from academic_admin import create_course,activate_course,create_student
from enrollment_academic import create_group,assign_group

class ParseTests(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(parse_csv(b"cial\nZ00Z00001A\n"),("Z00Z00001A",))
        for raw in (b"nombre\nA\n",b"cial\n",b"cial\nREAL\n",b"cial\nZ00Z00001A\nZ00Z00001A\n",b"x"*262145):
            with self.assertRaises(ValueError):
                parse_csv(raw)

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class DatabaseTests(unittest.TestCase):
    def test_import(self):
        import psycopg
        with psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            course=create_course(db,2026)
            activate_course(db,course)
            a=create_group(db,course,"ESO","1","1A")
            b=create_group(db,course,"ESO","1","1B")
            existing=create_student(db,"Z00Z00001A")
            raw=b"cial\nZ00Z00001A\nZ00Z00002A\n"
            self.assertEqual(import_group(db,course,a,raw),{"nuevos":1,"matricular":1,"existentes":0,"conflictos":0})
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.alumnado").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.matriculas").fetchone()[0],0)
            import_group(db,course,a,raw,preview=False)
            self.assertEqual(import_group(db,course,a,raw)["existentes"],2)
            import_group(db,course,a,raw,preview=False)
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.movimientos_matricula").fetchone()[0],2)
            self.assertEqual(import_group(db,course,b,raw)["conflictos"],2)
            with self.assertRaises(ValueError):
                import_group(db,course,b,b"cial\nZ00Z00001A\nZ00Z00003A\n",preview=False)
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.alumnado").fetchone()[0],2)
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.matriculas WHERE grupo_id=%s",(b,)).fetchone()[0],0)

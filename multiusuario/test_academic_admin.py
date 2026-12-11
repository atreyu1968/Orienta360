"""Pruebas de cursos y CIAL exclusivamente sintéticos."""
import os
import unittest
from pathlib import Path
from academic_admin import create_course,activate_course,close_course,list_courses,create_student,student_history
from user_admin import create_user,list_students

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class AcademicTests(unittest.TestCase):
    def test_academic_history(self):
        import psycopg
        with psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            a=create_course(db,2026)
            b=create_course(db,2027)
            self.assertTrue(activate_course(db,a))
            self.assertFalse(activate_course(db,a))
            with self.assertRaises(ValueError):
                activate_course(db,b)
            student=create_student(db,"Z00Z00001A")
            with self.assertRaises(psycopg.errors.UniqueViolation):
                create_student(db,"Z00Z00001A")
            with self.assertRaises(ValueError):
                create_student(db,"INVALIDO")
            uid,_=create_user(db,"orientador.demo")
            first=db.execute("INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo) VALUES (%s,%s,%s,'DEMO 1') RETURNING id",(student,a,uid)).fetchone()[0]
            self.assertTrue(close_course(db,a))
            self.assertFalse(close_course(db,a))
            self.assertTrue(activate_course(db,b))
            with self.assertRaises(ValueError):
                activate_course(db,a)
            second=db.execute("INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo) VALUES (%s,%s,%s,'DEMO 2') RETURNING id",(student,b,uid)).fetchone()[0]
            self.assertEqual([r[0] for r in student_history(db,student)],[second,first])
            self.assertEqual(len(list_students(db)),1)
            self.assertEqual([(r[1],r[3]) for r in list_courses(db)],[(2027,"activo"),(2026,"cerrado")])

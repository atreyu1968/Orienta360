"""Prueba de matrículas sintéticas, grupos e historial."""
import os
import unittest
from pathlib import Path
from academic_admin import create_course,activate_course,close_course,create_student
from enrollment_academic import create_group,assign_group,list_groups,student_enrollments,group_students

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class EnrollmentAcademicTests(unittest.TestCase):
    def test_group_lifecycle(self):
        import psycopg
        with psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            a=create_course(db,2026)
            b=create_course(db,2027)
            g1=create_group(db,a,"CFGM","1º Gestión Administrativa","1GA-A")
            g2=create_group(db,a,"CFGM","1º Gestión Administrativa","1GA-B")
            g3=create_group(db,b,"CFGM","2º Gestión Administrativa","2GA-A")
            sid=create_student(db,"Z00Z00001A")
            with self.assertRaises(ValueError):
                assign_group(db,sid,a,g1)
            activate_course(db,a)
            with self.assertRaises(ValueError):
                assign_group(db,sid,a,g3)
            self.assertTrue(assign_group(db,sid,a,g1))
            self.assertFalse(assign_group(db,sid,a,g1))
            self.assertTrue(assign_group(db,sid,a,g2))
            self.assertEqual(len(group_students(db,a,g1)),0)
            self.assertEqual(group_students(db,a,g2)[0][0],sid)
            self.assertEqual({r[0]:r[4] for r in list_groups(db,a)},{g1:0,g2:1})
            self.assertEqual(db.execute("SELECT grupo_anterior,grupo_nuevo FROM orienta.movimientos_matricula ORDER BY id").fetchall(),[(None,g1),(g1,g2)])
            close_course(db,a)
            with self.assertRaises(ValueError):
                assign_group(db,sid,a,g1)
            with self.assertRaises(ValueError):
                create_group(db,a,"ESO","1","1A")
            activate_course(db,b)
            self.assertTrue(assign_group(db,sid,b,g3))
            self.assertEqual([(r[0],r[5]) for r in student_enrollments(db,sid)],[(2027,"2GA-A"),(2026,"1GA-B")])
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.alumnado").fetchone()[0],1)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                db.execute("UPDATE orienta.matriculas SET grupo_id=%s WHERE alumno_id=%s AND curso_id=%s",(g3,sid,a))

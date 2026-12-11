"""Permisos masivos explícitos en un grupo DEMO."""
import os
import unittest
from pathlib import Path
from academic_admin import create_course,activate_course,create_student
from enrollment_academic import create_group,assign_group
from user_admin import create_user,set_access,list_access,preview_group_access,grant_group_access

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class GroupPermissionsTests(unittest.TestCase):
    def test_explicit_grants(self):
        import psycopg
        with psycopg.connect(os.environ["ORIENTA_TEST_DSN"],autocommit=True) as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            course=create_course(db,2026)
            activate_course(db,course)
            group=create_group(db,course,"ESO","1","1A")
            other=create_group(db,course,"ESO","1","1B")
            uid,_=create_user(db,"orientador.demo")
            a,b,c=[create_student(db,f"Z00Z{i:05d}A") for i in range(1,4)]
            for student in (a,b):
                assign_group(db,student,course,group)
            assign_group(db,c,course,other)
            set_access(db,uid,a,"edicion")
            snapshot=preview_group_access(db,uid,course,group,"lectura")
            self.assertEqual(snapshot,{"ids":(a,b),"nuevos":1,"ampliados":0,"conservados":1})
            self.assertEqual(grant_group_access(db,uid,course,group,"lectura",snapshot["ids"]),1)
            self.assertEqual([(r[0],r[3]) for r in list_access(db,uid)],[(a,True),(b,False)])
            self.assertEqual(grant_group_access(db,uid,course,group,"lectura",snapshot["ids"]),0)
            assign_group(db,c,course,group)
            with self.assertRaises(ValueError):
                grant_group_access(db,uid,course,group,"edicion",snapshot["ids"])
            fresh=preview_group_access(db,uid,course,group,"edicion")
            self.assertEqual(fresh["nuevos"],1)
            self.assertEqual(fresh["ampliados"],1)
            self.assertEqual(grant_group_access(db,uid,course,group,"edicion",fresh["ids"]),2)
            self.assertEqual([(r[0],r[3]) for r in list_access(db,uid)],[(a,True),(b,True),(c,True)])
            self.assertEqual(db.execute("SELECT alumno_id,grupo_id FROM orienta.auditoria WHERE accion LIKE 'PERMISO_GRUPO%' ORDER BY id").fetchall().count((b,group)),2)
            with self.assertRaises(ValueError):
                grant_group_access(db,uid,course,group,"ninguno",fresh["ids"])

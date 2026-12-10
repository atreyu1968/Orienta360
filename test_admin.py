import unittest
import sqlite3
from academic_demo import open_demo, history
from academic_admin import create_year, activate_year, create_teaching, save_group, transfer

class AdminTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def test_copy_structure_only(self):
        uid=create_year(self.db,2028,1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM grupos WHERE curso_id=?",(uid,)).fetchone()[0],4)
        self.assertEqual(self.db.execute("SELECT count(*) FROM matriculas WHERE curso_id=?",(uid,)).fetchone()[0],0)
    def test_duplicate_year(self):
        with self.assertRaises(sqlite3.IntegrityError):
            create_year(self.db,2026)
    def test_activation(self):
        activate_year(self.db,2)
        self.assertEqual(self.db.execute("SELECT estado FROM cursos_academicos WHERE id=1").fetchone()[0],"cerrado")
        self.assertEqual(self.db.execute("SELECT estado FROM cursos_academicos WHERE id=2").fetchone()[0],"activo")
        self.assertEqual(len(history(self.db,1)),1)
        with self.assertRaises(ValueError):
            activate_year(self.db,1)
    def test_teaching_and_group(self):
        tid=create_teaching(self.db,"FPB","SA","Servicios Administrativos","Administración y Gestión")
        gid=save_group(self.db,1,tid,1,"A","manana")
        save_group(self.db,1,tid,1,"B","tarde",group_id=gid)
        self.assertEqual(self.db.execute("SELECT nombre,turno FROM grupos WHERE id=?",(gid,)).fetchone(),("B","tarde"))
    def test_preserve_group_with_history(self):
        with self.assertRaises(ValueError):
            save_group(self.db,1,2,1,"C","manana",group_id=2)
    def test_transfer(self):
        new=transfer(self.db,1,2,3,"2026-11-02")
        self.assertEqual(self.db.execute("SELECT fecha_baja FROM matriculas WHERE id=1").fetchone()[0],"2026-11-01")
        self.assertEqual(self.db.execute("SELECT grupo_id FROM matriculas WHERE id=?",(new,)).fetchone()[0],3)
        self.assertEqual(self.db.execute("SELECT matricula_id FROM intervenciones WHERE id=1").fetchone()[0],1)
        self.assertEqual(len(history(self.db,1)),2)
    def test_invalid_transfer_atomic(self):
        with self.assertRaises(ValueError):
            transfer(self.db,1,2,5,"2026-11-02")
        self.assertIsNone(self.db.execute("SELECT fecha_baja FROM matriculas WHERE id=1").fetchone()[0])
    def test_same_day_transfer_rejected(self):
        with self.assertRaises(ValueError):
            transfer(self.db,1,2,3,"2026-09-10")
    def test_closed_group(self):
        activate_year(self.db,2)
        with self.assertRaises(ValueError):
            save_group(self.db,1,2,1,"C","manana")

if __name__=="__main__":
    unittest.main()

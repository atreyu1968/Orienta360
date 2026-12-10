"""Pruebas del modelo académico usando SQLite EN MEMORIA y datos sintéticos.
No es almacenamiento de expedientes ni sustituye las pruebas SQLCipher.
"""
import sqlite3
import unittest
from pathlib import Path

class AcademicTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        self.db.executescript("""
        INSERT INTO cursos_academicos VALUES (1,2026,2027,'activo'),(2,2027,2028,'planificado');
        INSERT INTO ensenanzas VALUES (1,'ESO','ESO','ESO',NULL),(2,'FPGM','GA','Gestión Administrativa','Administración y Gestión');
        INSERT INTO grupos(id,curso_id,ensenanza_id,nivel,nombre) VALUES (1,1,1,4,'A'),(2,2,2,1,'A'),(3,1,1,4,'B');
        INSERT INTO alumnado VALUES (1,'Z00Z00000Z','FICTICIO','PRUEBA'),(2,NULL,'PROVISIONAL','PRUEBA');
        INSERT INTO matriculas(id,alumno_id,curso_id,grupo_id,fecha_alta) VALUES (1,1,1,1,'2026-09-10'),(2,1,2,2,'2027-09-10');
        INSERT INTO intervenciones(id,alumno_id,curso_id,matricula_id,fecha,categoria) VALUES (1,1,1,1,'2026-10-10','prueba'),(2,1,2,2,'2027-10-10','prueba');
        """)
    def test_historial(self):
        self.assertEqual(self.db.execute("SELECT count(*) FROM intervenciones WHERE alumno_id=1").fetchone()[0],2)
        self.assertEqual(self.db.execute("SELECT count(DISTINCT alumno_id) FROM matriculas").fetchone()[0],1)
    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO alumnado VALUES (3,'Z00Z00000Z','OTRO','PRUEBA')")
    def test_format(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO alumnado VALUES (3,'1234567890','OTRO','PRUEBA')")
    def test_provisional(self):
        self.db.execute("UPDATE alumnado SET cial='Z00Z00001Z' WHERE id=2")
        self.assertEqual(self.db.execute("SELECT cial FROM alumnado WHERE id=2").fetchone()[0],"Z00Z00001Z")
    def test_course_mismatch(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO matriculas(alumno_id,curso_id,grupo_id,fecha_alta) VALUES (2,1,2,'2026-10-01')")
    def test_wrong_student(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO intervenciones(alumno_id,curso_id,matricula_id,fecha,categoria) VALUES (2,1,1,'2026-10-10','prueba')")
    def test_transfer(self):
        self.db.execute("UPDATE matriculas SET fecha_baja='2026-11-01' WHERE id=1")
        self.db.execute("INSERT INTO matriculas(alumno_id,curso_id,grupo_id,fecha_alta) VALUES (1,1,3,'2026-11-02')")
        self.assertEqual(self.db.execute("SELECT count(*) FROM matriculas WHERE alumno_id=1 AND curso_id=1").fetchone()[0],2)
    def test_one_active_year(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE cursos_academicos SET estado='activo' WHERE id=2")
    def test_cial_update_preserves_history(self):
        self.db.execute("UPDATE alumnado SET cial='Z00Z00002Z' WHERE id=1")
        self.assertEqual(self.db.execute("SELECT count(*) FROM intervenciones WHERE alumno_id=1").fetchone()[0],2)
if __name__=="__main__":
    unittest.main()

import unittest
from academic_demo import open_demo
from academic_admin import transfer,activate_year
from diversidad import create_measure,review_measure,listing,detail,pending

class DiversityTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,kind="Condiciones de evaluación FP",ref="Módulo ficticio; RA2; CE a",review="2026-11-12"):
        return create_measure(self.db,1,1,"2026-10-12",kind,"Barreras ficticias","Objetivos ficticios","Acciones ficticias","FICTICIO PROFESIONAL",ref,review)
    def test_create(self):
        mid=self.create()
        row,notes=detail(self.db,1,mid)
        self.assertEqual(row[8],"propuesta")
        self.assertEqual(len(notes),1)
        self.assertEqual(listing(self.db,1)[0][0],mid)
    def test_stage(self):
        with self.assertRaises(ValueError):
            self.create("PDC propuesto")
        self.assertEqual(listing(self.db,1),[])
        transfer(self.db,1,2,1,"2026-10-11")
        self.create("PDC propuesto","")
        with self.assertRaises(ValueError):
            self.create("Apoyo FEOE")
    def test_reference_required(self):
        with self.assertRaises(ValueError):
            self.create(ref="")
    def test_lifecycle(self):
        mid=self.create()
        review_measure(self.db,1,mid,"2026-10-13","en_aplicacion","En progreso","Acuerdo ficticio","2026-11-12")
        review_measure(self.db,1,mid,"2026-11-12","en_aplicacion","Requiere ajuste","Evidencia ficticia","2026-12-01")
        review_measure(self.db,1,mid,"2026-12-01","finalizada","Objetivo alcanzado","Cierre ficticio")
        row,notes=detail(self.db,1,mid)
        self.assertEqual(row[8],"finalizada")
        self.assertIsNone(row[7])
        self.assertEqual(len(notes),4)
        self.assertEqual(pending(self.db,1,"2026-12-31"),[])
    def test_review_required(self):
        mid=self.create()
        with self.assertRaises(ValueError):
            review_measure(self.db,1,mid,"2026-10-13","en_aplicacion","En progreso","Nota")
        self.assertEqual(detail(self.db,1,mid)[0][8],"propuesta")
    def test_invalid_transition(self):
        mid=self.create()
        with self.assertRaises(ValueError):
            review_measure(self.db,1,mid,"2026-10-13","finalizada","Objetivo alcanzado","Nota")
    def test_wrong_owner(self):
        mid=self.create()
        with self.assertRaises(ValueError):
            detail(self.db,99,mid)
        with self.assertRaises(ValueError):
            review_measure(self.db,99,mid,"2026-10-13","descartada","Pendiente de valorar","Nota")
    def test_pending(self):
        mid=self.create()
        self.assertEqual(pending(self.db,1,"2026-11-11"),[])
        self.assertEqual(pending(self.db,1,"2026-11-12")[0][0],mid)
    def test_closed_year(self):
        mid=self.create()
        activate_year(self.db,2)
        with self.assertRaises(ValueError):
            review_measure(self.db,1,mid,"2026-10-13","descartada","Pendiente de valorar","Nota")
        self.assertEqual(detail(self.db,1,mid)[0][8],"propuesta")
    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            self.create(review="2026-10-11")
    def test_discard(self):
        mid=self.create()
        review_measure(self.db,1,mid,"2026-10-13","descartada","Pendiente de valorar","Motivo ficticio")
        self.assertEqual(detail(self.db,1,mid)[0][8],"descartada")

if __name__=="__main__":
    unittest.main()

import unittest
from referente_ix_matriz import TABLES,prepare,check_geometry
def pick(table,col,level):
    return {"tabla":table,"columna":col,"nivel":level}
class MatrixTests(unittest.TestCase):
    def test_geometry(self):
        self.assertTrue(check_geometry())
        self.assertEqual({k:len(v["labels"]) for k,v in TABLES.items()},{"IX.C-PRI":9,"IX.C-ESO":14,"IX.C-COMP":8,"IX.D-MAT":10,"IX.D-COMP":8})
    def test_explicit_referents_and_competencies(self):
        rows=prepare("IX.C",[pick("IX.C-PRI",6,"6.º Primaria"),pick("IX.C-ESO",6,"2.º ESO"),pick("IX.C-COMP",2,"1.º ESO")])
        self.assertEqual([r["pagina"] for r in rows],[4,4,5])
        self.assertEqual(rows[1]["materia"],"Matemáticas")
        self.assertEqual(rows[2]["materia"],"STEM")
    def test_blank(self):
        self.assertEqual(prepare("IX.C",[]),[])
        self.assertEqual(prepare("IX.C",[pick("IX.C-ESO",0,"Sin valorar")]),[])
    def test_no_grade_conversion(self):
        for level in ("PA","AD","MA","EX","3.º ESO"):
            with self.assertRaises(ValueError):prepare("IX.D",[pick("IX.D-COMP",0,level)])
    def test_no_cross_variant(self):
        with self.assertRaises(ValueError):prepare("IX.C",[pick("IX.D-MAT",0,"1.º PDC")])
    def test_duplicate_column(self):
        with self.assertRaises(ValueError):prepare("IX.C",[pick("IX.C-ESO",0,"1.º ESO"),pick("IX.C-ESO",0,"2.º ESO")])
    def test_special_printed_cells(self):
        rows=prepare("IX.D",[pick("IX.D-MAT",6,"1.º PDC"),pick("IX.D-MAT",7,"2.º PDC"),pick("IX.D-COMP",0,"2.º PDC")])
        self.assertEqual([r["revision_posicion"] for r in rows],[True,True,False])
    def test_invalid_columns(self):
        for col in (-1,14,True,"1"):
            with self.assertRaises(ValueError):prepare("IX.C",[pick("IX.C-ESO",col,"1.º ESO")])
if __name__=="__main__":unittest.main()

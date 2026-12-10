import unittest
from academic_demo import open_demo, parse_csv, preview, apply_import, roster, history, DEMO_CSV

class ImportTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def rows(self,cial="Z00Z00001Z",nombre="FICTICIO UNO",apellidos="PRUEBA"):
        return parse_csv(f"cial;nombre;apellidos\n{cial};{nombre};{apellidos}\n".encode())
    def execute_import(self,rows,gid=2,start="2026-09-10"):
        return apply_import(self.db,rows,gid,start,preview(self.db,rows,gid,start))
    def test_new_and_repeat(self):
        rows=parse_csv(DEMO_CSV.encode())
        self.assertEqual(self.execute_import(rows),2)
        self.assertEqual(self.execute_import(rows),0)
        self.assertEqual(len(roster(self.db,2)),3)
    def test_next_year(self):
        self.assertEqual(self.execute_import(self.rows(),5,"2027-09-10"),1)
        self.assertEqual(len(history(self.db,1)),2)
        self.assertEqual(self.db.execute("SELECT count(*) FROM alumnado").fetchone()[0],1)
    def test_other_group(self):
        self.assertEqual(preview(self.db,self.rows(),3,"2026-09-10")[0].action,"ERROR")
    def test_conflicting_name(self):
        self.assertEqual(preview(self.db,self.rows(nombre="FICTICIO OTRO"),2,"2026-09-10")[0].action,"ERROR")
    def test_duplicate_batch_atomic(self):
        row=self.rows("Z00Z00009Z","FICTICIO NUEVE")[0]
        rows=[row,row]
        with self.assertRaises(ValueError):
            self.execute_import(rows)
        self.assertEqual(self.db.execute("SELECT count(*) FROM alumnado").fetchone()[0],1)
    def test_stale_preview(self):
        rows=parse_csv(DEMO_CSV.encode())
        approval=preview(self.db,rows,2,"2026-09-10")
        self.execute_import(rows)
        with self.assertRaises(ValueError):
            apply_import(self.db,rows,2,"2026-09-10",approval)
    def test_demo_only(self):
        self.assertEqual(preview(self.db,self.rows(nombre="NOMBRE"),2,"2026-09-10")[0].action,"ERROR")
    def test_wrong_date(self):
        with self.assertRaises(ValueError):
            self.execute_import(self.rows(),2,"2027-09-10")
    def test_bad_headers(self):
        with self.assertRaises(ValueError):
            parse_csv(b"nombre;cial\nTEST;Z00Z00000Z\n")
    def test_bad_columns(self):
        with self.assertRaises(ValueError):
            parse_csv(b"cial;nombre;apellidos\nZ00Z00000Z;FICTICIO\n")

if __name__=="__main__":
    unittest.main()

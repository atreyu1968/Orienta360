import unittest
import json
from academic_demo import open_demo
from academic_admin import save_group,transfer
from curriculo_fp import CATALOG,available,make_reference,describe,PREFIX
from diversidad import create_measure,detail

class CurriculumTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def second_year(self):
        gid=save_group(self.db,1,2,2,"A","manana")
        transfer(self.db,1,2,gid,"2026-10-11")
    def ref(self,ra="RA2",criteria=("a","d")):
        return make_reference(self.db,1,1,"2026-10-12","ADG","GA","0443",ra,criteria)
    def measure(self,**kw):
        return create_measure(self.db,1,1,"2026-10-12","Condiciones de evaluación FP","Barrera ficticia","Objetivo ficticio","Acción ficticia","FICTICIO PROFESIONAL",**kw)
    def test_counts(self):
        ra=CATALOG["ADG"]["ciclos"]["GA"]["modulos"]["0443"]["ra"]
        self.assertEqual([len(r["ce"]) for r in ra.values()],[7,8,9,10])
    def test_first_year_rejected(self):
        self.assertEqual(available(self.db,1,1,"2026-10-12"),[])
        with self.assertRaises(ValueError):
            self.ref()
    def test_second_year(self):
        self.second_year()
        self.assertEqual(available(self.db,1,1,"2026-10-12")[0][:3],("ADG","GA","0443"))
        self.assertIn("RA2",describe(self.ref()))
    def test_bad_criterion(self):
        self.second_year()
        for criteria in (("i",),("a","a"),()):
            with self.assertRaises(ValueError):
                self.ref(criteria=criteria)
    def test_invalid_ra(self):
        self.second_year()
        with self.assertRaises(ValueError):
            self.ref("RA9")
    def test_measure_snapshot(self):
        self.second_year()
        mid=self.measure(curriculum=("ADG","GA","0443","RA2",["a","d"]))
        row,_=detail(self.db,1,mid)
        data=json.loads(row[6][len(PREFIX):])
        self.assertEqual(data["ce"],["a","d"])
        self.assertEqual(data["modulo"],"0443")
        self.assertIn("boe.es",data["fuente"])
    def test_manual_legacy(self):
        mid=self.measure(reference="Referencia manual ficticia")
        self.assertIn("sin cotejo",describe(detail(self.db,1,mid)[0][6]))
    def test_no_forged_or_dual_reference(self):
        self.second_year()
        with self.assertRaises(ValueError):
            self.measure(reference=self.ref())
        with self.assertRaises(ValueError):
            self.measure(reference="Manual",curriculum=("ADG","GA","0443","RA2",["a"]))
    def test_wrong_cycle(self):
        gid=save_group(self.db,1,3,2,"B","manana")
        transfer(self.db,1,2,gid,"2026-10-11")
        with self.assertRaises(ValueError):
            self.ref()

if __name__=="__main__":
    unittest.main()

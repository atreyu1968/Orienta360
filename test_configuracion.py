import unittest
from academic_demo import open_demo
from academic_admin import transfer
from configuracion import (centre,save_centre,profile,save_profile,age_at,COMPETENCIAS,
    add_competencies,competencies,add_reference,references)
from informes import fields,new_report,get

class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def eso(self):
        transfer(self.db,1,2,1,"2026-10-11")
    def test_centre(self):
        save_centre(self.db,"IES FICTICIO DOS","DEMO-002","","EOEP FICTICIO","FICTICIO PROFESIONAL")
        self.assertEqual(centre(self.db)[1],"DEMO-002")
        with self.assertRaises(ValueError):
            save_centre(self.db,"IES REAL","38000000","","EOEP FICTICIO","FICTICIO PROFESIONAL")
    def test_profile(self):
        save_profile(self.db,1,"PRUEBA","","2010-12-11")
        self.assertEqual(profile(self.db,1)[2],"2010-12-11")
        self.assertEqual(age_at(profile(self.db,1)[2],"2026-12-10"),15)
        self.assertEqual(age_at(profile(self.db,1)[2],"2026-12-11"),16)
    def test_bad_profile(self):
        with self.assertRaises(ValueError):
            save_profile(self.db,1,"OTRO","","2010-12-11")
    def test_competencies(self):
        self.eso()
        levels={k:"AD" for k in COMPETENCIAS}
        add_competencies(self.db,1,1,"2026-10-12",levels,"Observación ficticia")
        add_competencies(self.db,1,1,"2026-11-12",dict(levels,CD="MA"))
        self.assertEqual(len(competencies(self.db,1)),2)
        self.assertEqual(competencies(self.db,1)[0][3]["CD"],"MA")
    def test_incomplete(self):
        self.eso()
        with self.assertRaises(ValueError):
            add_competencies(self.db,1,1,"2026-10-12",{"CCL":"AD"})
        self.assertEqual(competencies(self.db,1),[])
    def test_fp_blocked(self):
        with self.assertRaises(ValueError):
            add_competencies(self.db,1,1,"2026-10-12",{k:"AD" for k in COMPETENCIAS})
    def test_reference(self):
        self.eso()
        add_reference(self.db,1,1,"2026-10-12","Matemáticas","Referente ficticio","Evidencia ficticia")
        self.assertEqual(references(self.db,1)[0][3],"Matemáticas")
        self.assertEqual(references(self.db,2),[])
    def test_report_snapshot(self):
        save_centre(self.db,"IES FICTICIO DOS","DEMO-002","","EOEP FICTICIO","FICTICIO PROFESIONAL")
        rid=new_report(self.db,1,1,"2026-10-12","ORI-14",{k:"" for k in fields("ORI-14")})
        save_centre(self.db,"IES FICTICIO TRES","DEMO-003","","EOEP FICTICIO","FICTICIO PROFESIONAL")
        self.assertEqual(get(self.db,1,rid)["contenido"]["centro"]["codigo"],"DEMO-002")

if __name__=="__main__":
    unittest.main()

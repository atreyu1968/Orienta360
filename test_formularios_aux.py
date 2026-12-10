import unittest
from academic_demo import open_demo
from academic_admin import transfer
from configuracion import add_competencies,COMPETENCIAS
from informes import fields,new_report,get,update,preview_text
from formularios_aux import MODELS

class AnnexTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,code,**kw):
        return new_report(self.db,1,1,"2026-11-12",code,{k:"" for k in fields(code)},**kw)
    def eso(self):
        transfer(self.db,1,2,1,"2026-10-11")
    def test_consent_blank(self):
        rid=self.create("AUX-EOEP-VIII")
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["campos"]["Opción comunicada para el ejemplo"],"")
        self.assertIn("No sustituye el original",preview_text(get(self.db,1,rid)))
    def test_diversity_not_fp(self):
        for code in MODELS:
            if code.startswith("AUX-DIV"):
                with self.assertRaises(ValueError):
                    self.create(code)
    def test_explicit_competency(self):
        self.eso()
        cid=add_competencies(self.db,1,1,"2026-11-10",{k:"AD" for k in COMPETENCIAS})
        rid=self.create("AUX-DIV-3B",competency_id=cid)
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["campos"]["CD"],"AD")
        self.assertEqual(p["campos"]["Año de PDC determinado por equipo docente"],"")
        self.assertEqual(p["valoracion_origen"]["id"],cid)
    def test_wrong_competency(self):
        self.eso()
        with self.assertRaises(ValueError):
            self.create("AUX-DIV-3B",competency_id=999)
    def test_manual_choices(self):
        self.eso()
        rid=self.create("AUX-DIV-3B")
        v={k:"AD" for k in COMPETENCIAS}
        v.update({"Tutor/a (ficticio)":"FICTICIO TUTOR","Año de PDC determinado por equipo docente":"Primer año"})
        update(self.db,1,rid,1,v,True)
        self.assertEqual(get(self.db,1,rid)["estado"],"revisado")
    def test_no_real_dni(self):
        rid=self.create("AUX-EOEP-VIII")
        v=get(self.db,1,rid)["contenido"]["campos"]
        v["DNI de prueba 1"]="12345678Z"
        with self.assertRaises(ValueError):
            update(self.db,1,rid,1,v)
    def test_consent_optional_second(self):
        rid=self.create("AUX-EOEP-VIII")
        v=get(self.db,1,rid)["contenido"]["campos"]
        v.update({"Responsable legal 1 (ficticio)":"FICTICIO REPRESENTANTE","DNI de prueba 1":"DEMO-001","Lugar de firma previsto":"Lugar ficticio","Opción comunicada para el ejemplo":"Pendiente"})
        update(self.db,1,rid,1,v,True)
        self.assertIn("no acredita consentimiento",preview_text(get(self.db,1,rid)))
    def test_incomplete(self):
        self.eso()
        rid=self.create("AUX-DIV-3C")
        with self.assertRaises(ValueError):
            update(self.db,1,rid,1,{k:"" for k in fields("AUX-DIV-3C")},True)

if __name__=="__main__":
    unittest.main()

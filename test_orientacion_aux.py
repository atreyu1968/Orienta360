import unittest
from academic_demo import open_demo
from academic_admin import transfer,save_group
from configuracion import add_competencies,add_reference,COMPETENCIAS
from informes import fields,new_report,get,update,preview_text,render
from psicopedagogia_aux import PROP
from orientacion_aux import CO2,CO3,COF,FAM,REF,REFP,choices

class GuidanceTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def eso(self,level=4):
        gid=1 if level==4 else save_group(self.db,1,1,level,"B","manana")
        transfer(self.db,1,2,gid,"2026-10-11")
    def create(self,code,**kw):
        return new_report(self.db,1,1,"2026-11-12",code,{k:"" for k in fields(code)},**kw)
    def test_correct_stage(self):
        for code in (CO2,CO3,COF,FAM,REF,REFP):
            with self.assertRaises(ValueError):
                self.create(code)
    def test_second(self):
        self.eso(2)
        rid=self.create(CO2)
        self.assertEqual(get(self.db,1,rid)["contenido"]["nivel"],2)
        with self.assertRaises(ValueError):
            self.create(CO3)
    def test_third(self):
        self.eso(3)
        rid=self.create(CO3)
        self.assertEqual(get(self.db,1,rid)["contenido"]["campos"]["Itinerario acordado por equipo docente"],"")
    def test_competency_prefill(self):
        self.eso()
        cid=add_competencies(self.db,1,1,"2026-11-10",{k:"AD" for k in COMPETENCIAS})
        rid=self.create(COF,competency_id=cid)
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["campos"]["CD"],"AD")
        self.assertEqual(p["campos"]["Itinerario acordado por equipo docente"],"")
        with self.assertRaises(ValueError):
            self.create(REF,competency_id=cid)
    def test_reference_snapshot(self):
        self.eso()
        add_reference(self.db,1,1,"2026-10-12","Matemáticas","1.º ESO","Evidencia ficticia")
        latest=add_reference(self.db,1,1,"2026-11-10","Matemáticas","2.º ESO","Evidencia ficticia")
        rid=self.create(REF,reuse_references=True)
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["referentes_origen"],[latest])
        self.assertIn("2.º ESO",p["campos"]["Materias o ámbitos y referentes curriculares"])
        self.assertEqual(p["campos"]["Último nivel adecuado CD"],"")
        self.assertNotIn("AD",choices(REF,"Último nivel adecuado CD"))
    def test_acta(self):
        self.eso()
        rid=self.create(PROP)
        with self.assertRaises(ValueError):
            self.create(FAM,previous_id=rid)
        update(self.db,1,rid,1,{k:"Texto ficticio" for k in fields(PROP)},True)
        act=self.create(FAM,previous_id=rid)
        self.assertEqual(get(self.db,1,act)["contenido"]["acta_informe"]["id"],rid)
        self.assertEqual(get(self.db,1,act)["contenido"]["campos"]["Posición familiar expresada"],"")
        self.assertIn("Informe comunicado",preview_text(get(self.db,1,act)))
    def test_acta_disagreement(self):
        self.eso()
        rid=self.create(PROP)
        update(self.db,1,rid,1,{k:"Texto ficticio" for k in fields(PROP)},True)
        aid=self.create(FAM,previous_id=rid)
        vals={k:"Texto ficticio" for k in fields(FAM)}
        vals.update({"Hora de reunión HH:MM":"10:00","Posición familiar expresada":"Discrepancia expresada"})
        update(self.db,1,aid,1,vals,True)
        self.assertTrue(render(get(self.db,1,aid),"odt").startswith(b"PK"))
    def test_missing_references(self):
        self.eso()
        with self.assertRaises(ValueError):
            self.create(REF,reuse_references=True)

if __name__=="__main__":
    unittest.main()

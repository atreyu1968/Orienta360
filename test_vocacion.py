import unittest
from academic_demo import open_demo
from vocacion import create,get,add_event,listing,CODE
from agenda import worklist,dashboard
from informes import fields,new_report,get as get_report,update,render

class VocacionTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self):
        return create(self.db,1,1,"2026-10-12","Interés ficticio","Preferencias ficticias","Objetivo ficticio","FICTICIO PROFESIONAL","2026-12-01")
    def event(self,pid,**kw):
        v=dict(day="2026-11-12",kind="Entrevista alumnado",note="Nota ficticia",agreement="Acuerdo ficticio")
        v.update(kw)
        add_event(self.db,1,pid,**v)
    def report(self,pid,day="2026-11-15"):
        return new_report(self.db,1,1,day,CODE,{k:"" for k in fields(CODE)},guidance_id=pid)
    def test_create_and_duplicate(self):
        pid=self.create()
        self.assertEqual(listing(self.db,1)[0][0],pid)
        with self.assertRaises(ValueError): self.create()
    def test_alternatives_and_decision(self):
        pid=self.create()
        self.event(pid,kind="Comparación de alternativas",route="Bachillerato")
        self.event(pid,kind="Comparación de alternativas",route="FP Grado Medio")
        self.assertEqual(len(get(self.db,1,pid)[1]),2)
        with self.assertRaises(ValueError): self.event(pid,kind="Decisión expresada")
        self.event(pid,kind="Decisión expresada",route="FP Grado Medio")
        self.assertEqual(get(self.db,1,pid)[1][-1][2],"FP Grado Medio")
    def test_no_inferred_decision(self):
        pid=self.create()
        self.event(pid,kind="Comparación de alternativas",route="Bachillerato")
        r=get_report(self.db,1,self.report(pid))
        self.assertIn("No consta decisión",r["contenido"]["campos"]["Decisión expresada y próximos pasos"])
    def test_snapshot_and_cutoff(self):
        pid=self.create()
        self.event(pid,kind="Decisión expresada",route="FP Grado Medio")
        self.event(pid,day="2026-11-20",kind="Decisión expresada",route="Bachillerato")
        rid=self.report(pid)
        r=get_report(self.db,1,rid)["contenido"]
        self.assertIn("FP Grado Medio",r["campos"]["Decisión expresada y próximos pasos"])
        self.assertNotIn("Bachillerato",r["campos"]["Alternativas y actuaciones registradas"])
        self.assertEqual(r["plan_vocacional"]["id"],pid)
    def test_review_and_close(self):
        pid=self.create()
        self.event(pid,kind="Reprogramar revisión",review="2026-12-20")
        self.assertEqual(worklist(self.db,1,"2026-12-01"),[])
        self.event(pid,day="2026-12-20",kind="Cierre")
        self.assertEqual(worklist(self.db,1),[])
        with self.assertRaises(ValueError): self.event(pid,day="2026-12-21")
    def test_private_agenda(self):
        pid=self.create()
        row=worklist(self.db,1)[0]
        self.assertEqual(row[:4],("2026-12-01","","Revisión orientación",pid))
        self.assertIsNone(row[4])
        self.assertEqual(row[5],"")
        self.assertEqual(dashboard(self.db,1,"2026-12-02")["Revisiones vencidas"],1)
    def test_ownership_chronology(self):
        pid=self.create()
        self.event(pid)
        with self.assertRaises(ValueError): self.event(pid,day="2026-10-11")
        with self.assertRaises(ValueError): get(self.db,99,pid)
        with self.assertRaises(ValueError): self.report(999)
    def test_odt(self):
        pid=self.create()
        rid=self.report(pid)
        r=get_report(self.db,1,rid)
        update(self.db,1,rid,1,r["contenido"]["campos"],True)
        self.assertTrue(render(get_report(self.db,1,rid),"odt").startswith(b"PK"))

if __name__=="__main__":
    unittest.main()

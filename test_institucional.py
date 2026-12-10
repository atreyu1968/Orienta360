import unittest
from io import BytesIO
from zipfile import ZipFile
from academic_demo import open_demo
from academic_admin import transfer
from expediente import new_action,follow_up
from solicitudes import new_request
from agenda import create_task
from institucional import statistics,create_document,get,save,keys,listing,preview,render

class InstitutionalTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,kind="trimestral",start="2026-09-01",end="2026-12-31"):
        return create_document(self.db,1,kind,start,end)
    def test_period(self):
        with self.assertRaises(ValueError):
            self.create(start="2026-08-31")
        with self.assertRaises(ValueError):
            self.create("plan")
        self.create("plan",end="2027-08-31")
    def test_counts_distinct(self):
        transfer(self.db,1,2,3,"2026-11-02")
        stats=statistics(self.db,1,"2026-09-01","2026-12-31")
        self.assertEqual(stats["totales"]["Alumnado matriculado en algún momento del periodo"],1)
        self.assertEqual(stats["matriculas_por_etapa"],{"FPGM":1})
    def test_event_dates(self):
        iid=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio")
        follow_up(self.db,1,iid,"2026-11-12","Seguimiento ficticio")
        new_request(self.db,1,1,"2026-11-12","Tutoría","Motivo ficticio")
        create_task(self.db,1,"2026-11-20","09:00","Tarea de departamento","Tarea ficticia")
        s=statistics(self.db,1,"2026-11-01","2026-11-30")["totales"]
        self.assertEqual(s["Intervenciones registradas"],0)
        self.assertEqual(s["Seguimientos de intervenciones"],1)
        self.assertEqual(s["Solicitudes recibidas"],1)
        self.assertEqual(s["Citas/tareas por fecha programada"],1)
    def test_no_personal_auto(self):
        new_request(self.db,1,1,"2026-10-12","Tutoría","Texto individual ficticio")
        text=preview(get(self.db,1,self.create()))
        self.assertNotIn("Z00Z00001Z",text)
        self.assertNotIn("FICTICIO UNO",text)
        self.assertNotIn("Texto individual ficticio",text)
    def test_refresh_snapshot(self):
        did=self.create()
        new_request(self.db,1,1,"2026-10-12","Tutoría","Motivo")
        before=get(self.db,1,did)
        self.assertEqual(before["contenido"]["estadisticas"]["totales"]["Solicitudes recibidas"],0)
        save(self.db,1,did,1,before["contenido"]["campos"],refresh_stats=True)
        self.assertEqual(get(self.db,1,did)["contenido"]["estadisticas"]["totales"]["Solicitudes recibidas"],1)
    def test_review_and_lock(self):
        did=self.create()
        vals={k:"Texto ficticio" for k in keys("trimestral")}
        with self.assertRaises(ValueError):
            save(self.db,1,did,1,{k:"" for k in vals},review=True)
        save(self.db,1,did,1,vals,review=True)
        with self.assertRaises(ValueError):
            save(self.db,1,did,2,vals)
        self.assertEqual(get(self.db,1,did)["estado"],"revisado")
    def test_isolation(self):
        did=self.create()
        self.assertEqual(listing(self.db,2),[])
        with self.assertRaises(ValueError):
            get(self.db,2,did)
    def test_exports(self):
        from docx import Document
        did=self.create("memoria",end="2027-08-31")
        with self.assertRaises(ValueError):
            render(get(self.db,1,did),"pdf")
        save(self.db,1,did,1,{k:"Valoración ficticia" for k in keys("memoria")},True)
        d=get(self.db,1,did)
        self.assertTrue(render(d,"pdf").startswith(b"%PDF-"))
        doc=Document(BytesIO(render(d,"docx")))
        self.assertTrue(any("Indicadores agregados" in p.text for p in doc.paragraphs))
        with ZipFile(BytesIO(render(d,"odt"))) as z:
            self.assertEqual(z.read("mimetype"),b"application/vnd.oasis.opendocument.text")
            self.assertIn(b"Indicadores agregados",z.read("content.xml"))

if __name__=="__main__":
    unittest.main()

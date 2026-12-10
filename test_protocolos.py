import unittest
from academic_demo import open_demo
from protocolos import create,get,add_event,listing,SOURCES
from agenda import worklist,dashboard

class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,**kw):
        v=dict(kind="Acoso escolar y ciberacoso",reference="DEMO-001",owner="Orientación",
            source_version="Versión ficticia contrastada",review="2026-12-01",basis="Fecha de ejemplo acordada")
        v.update(kw)
        return create(self.db,1,1,"2026-10-12",**v)
    def event(self,pid,**kw):
        v=dict(day="2026-11-12",kind="Coordinación",owner="Dirección",reference="DEMO-002",note="Actuación ficticia")
        v.update(kw)
        add_event(self.db,1,pid,**v)
    def test_create(self):
        pid=self.create()
        row,events=get(self.db,1,pid)
        self.assertEqual(row[3],SOURCES[row[2]])
        self.assertEqual(row[7],"seguimiento")
        self.assertEqual(len(events),1)
    def test_invalid_inputs(self):
        for v in (dict(kind="Otro"),dict(reference="REAL"),dict(owner="Sin función"),dict(source_version=""),dict(basis=""),dict(review="2026-10-11")):
            with self.assertRaises(ValueError):
                self.create(**v)
        self.assertEqual(listing(self.db,1),[])
    def test_reserved_agenda(self):
        pid=self.create()
        r=worklist(self.db,1)[0]
        self.assertEqual(r[:4],("2026-12-01","","Revisión reservada",pid))
        self.assertIsNone(r[4])
        self.assertEqual(r[5:7],("","Consultar módulo reservado"))
        self.assertEqual(dashboard(self.db,1,"2026-12-02")["Revisiones vencidas"],1)
    def test_keep_review(self):
        pid=self.create()
        self.event(pid)
        self.assertEqual(get(self.db,1,pid)[0][8],"2026-12-01")
    def test_reschedule(self):
        pid=self.create()
        self.event(pid,kind="Revisión programada",review="2026-12-20",basis="Acuerdo de prueba")
        self.assertEqual(worklist(self.db,1,"2026-12-01"),[])
        self.assertEqual(worklist(self.db,1)[0][0],"2026-12-20")
    def test_close(self):
        pid=self.create()
        self.event(pid,kind="Cierre comunicado")
        self.assertEqual(get(self.db,1,pid)[0][7],"cerrado")
        self.assertEqual(worklist(self.db,1),[])
        with self.assertRaises(ValueError):
            self.event(pid)
    def test_chronology(self):
        pid=self.create()
        self.event(pid)
        with self.assertRaises(ValueError):
            self.event(pid,day="2026-10-13")
    def test_owner_course(self):
        pid=self.create()
        self.assertEqual(listing(self.db,2),[])
        with self.assertRaises(ValueError):
            get(self.db,999,pid)
    def test_no_accidental_reschedule(self):
        pid=self.create()
        with self.assertRaises(ValueError):
            self.event(pid,review="2026-12-20",basis="Fecha de prueba")
        self.assertEqual(len(get(self.db,1,pid)[1]),1)

if __name__=="__main__":
    unittest.main()

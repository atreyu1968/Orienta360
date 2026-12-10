import unittest
from academic_demo import open_demo
from asistencia import create,get,add_event,listing
from agenda import worklist,dashboard

class AttendanceTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self):
        return create(self.db,1,1,"2026-10-12","Absentismo comunicado","Tutoría","Objetivo ficticio","FICTICIO PROFESIONAL","2026-12-01")
    def event(self,cid,**kw):
        v=dict(day="2026-11-12",kind="Entrevista alumnado",note="Nota ficticia",agreements="Acuerdo ficticio")
        v.update(kw)
        add_event(self.db,1,cid,**v)
    def test_create(self):
        cid=self.create()
        self.assertEqual(get(self.db,1,cid)[0][6],"abierto")
        self.assertEqual(listing(self.db,1)[0][0],cid)
    def test_duplicate(self):
        self.create()
        with self.assertRaises(ValueError): self.create()
    def test_attendance_summary(self):
        cid=self.create()
        self.event(cid,kind="Revisión de asistencia",start="2026-10-12",end="2026-11-10",total=80,unjustified=12,source="DEMO-EKADE")
        self.assertEqual(get(self.db,1,cid)[1][0][6:9],(80,12,"DEMO-EKADE"))
    def test_invalid_counts(self):
        cid=self.create()
        for total,absent in ((0,0),(10,11),(10,-1),(10.0,1)):
            with self.assertRaises(ValueError):
                self.event(cid,kind="Revisión de asistencia",start="2026-10-12",end="2026-11-10",total=total,unjustified=absent,source="DEMO-EKADE")
        self.assertEqual(get(self.db,1,cid)[1],[])
    def test_ordinary_event_keeps_review(self):
        cid=self.create()
        self.event(cid)
        self.assertEqual(get(self.db,1,cid)[0][7],"2026-12-01")
    def test_agenda_private(self):
        cid=self.create()
        r=worklist(self.db,1)[0]
        self.assertEqual(r[:4],("2026-12-01","","Revisión asistencia",cid))
        self.assertIsNone(r[4])
        self.assertEqual(r[5],"")
        self.assertEqual(dashboard(self.db,1,"2026-12-02")["Revisiones vencidas"],1)
    def test_reschedule_close(self):
        cid=self.create()
        self.event(cid,kind="Reprogramar revisión",review="2026-12-20")
        self.assertEqual(worklist(self.db,1,"2026-12-01"),[])
        self.event(cid,kind="Cierre del seguimiento",day="2026-12-20")
        self.assertEqual(worklist(self.db,1),[])
        with self.assertRaises(ValueError): self.event(cid,day="2026-12-21")
    def test_chronology_owner(self):
        cid=self.create()
        self.event(cid)
        with self.assertRaises(ValueError): self.event(cid,day="2026-10-13")
        with self.assertRaises(ValueError): get(self.db,99,cid)
        self.assertEqual(listing(self.db,2),[])

if __name__=="__main__":
    unittest.main()

import unittest
from academic_demo import open_demo
from academic_admin import activate_year
from expediente import new_action,follow_up
from solicitudes import new_request
from informes import new_report,fields,update
from diversidad import create_measure,review_measure
from agenda import create_task,reschedule,finish_task,task_detail,worklist,inbox,dashboard

class AgendaTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def task(self,aid=None):
        return create_task(self.db,1,"2026-11-12","09:00","Tarea de departamento","Tarea ficticia",aid=aid)
    def test_create_general(self):
        tid=self.task()
        row,events=task_detail(self.db,1,tid)
        self.assertIsNone(row[1])
        self.assertEqual(events[0][1],"creada")
    def test_create_student(self):
        tid=self.task(1)
        self.assertEqual(task_detail(self.db,1,tid)[0][1],1)
        self.assertEqual(self.db.execute("SELECT matricula_id FROM agenda_demo WHERE id=?",(tid,)).fetchone()[0],1)
    def test_invalid_slot(self):
        for day,hour in (("2027-09-10","09:00"),("2026-11-12","25:00"),("2026-09-01","09:00")):
            with self.assertRaises(ValueError):
                create_task(self.db,1,day,hour,"Tarea de departamento","Ejemplo",aid=1)
    def test_reschedule(self):
        tid=self.task()
        reschedule(self.db,1,tid,"2026-11-13","10:30","Motivo ficticio")
        row,events=task_detail(self.db,1,tid)
        self.assertEqual(row[2:4],("2026-11-13","10:30"))
        self.assertEqual(events[-1][1],"reprogramada")
    def test_cancel(self):
        tid=self.task()
        finish_task(self.db,1,tid,"cancelada","Motivo ficticio")
        self.assertEqual(worklist(self.db,1),[])
        self.assertEqual(worklist(self.db,1,include_closed=True)[0][7],"cancelada")
        with self.assertRaises(ValueError):
            reschedule(self.db,1,tid,"2026-11-13","10:30","Motivo")
    def test_course_isolation(self):
        tid=self.task()
        with self.assertRaises(ValueError):
            task_detail(self.db,2,tid)
        self.assertEqual(worklist(self.db,2),[])
        activate_year(self.db,2)
        with self.assertRaises(ValueError):
            finish_task(self.db,1,tid,"cancelada","Motivo")
    def test_derived_reviews(self):
        iid=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo",review="2026-11-12")
        mid=create_measure(self.db,1,1,"2026-10-12","Apoyo educativo","Barrera","Objetivo","Acción","Responsable",review="2026-11-12")
        rows=worklist(self.db,1,"2026-11-12")
        self.assertEqual(len(rows),2)
        self.assertEqual(len(worklist(self.db,1,"2026-11-11")),0)
        self.assertEqual(dashboard(self.db,1,"2026-11-13")["Revisiones vencidas"],2)
        self.assertEqual(self.db.execute("SELECT count(*) FROM agenda_demo").fetchone()[0],0)
        follow_up(self.db,1,iid,"2026-11-12","Cierre",True)
        review_measure(self.db,1,mid,"2026-11-12","descartada","Pendiente de valorar","Motivo")
        self.assertEqual(worklist(self.db,1),[])
    def test_reschedule_derived_review(self):
        iid=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo",review="2026-11-12")
        follow_up(self.db,1,iid,"2026-11-12","Seguimiento",next_review="2026-12-01")
        self.assertEqual(worklist(self.db,1,"2026-11-12"),[])
        self.assertEqual(worklist(self.db,1)[0][0],"2026-12-01")
        follow_up(self.db,1,iid,"2026-12-01","Seguimiento",next_review="")
        self.assertEqual(worklist(self.db,1),[])
    def test_inbox(self):
        sid=new_request(self.db,1,1,"2026-10-12","Tutoría","Motivo")
        rid=new_report(self.db,1,1,"2026-10-12","ORI-14",{k:"" for k in fields("ORI-14")})
        self.assertIn(("Solicitud",sid),[(r[0],r[1]) for r in inbox(self.db,1)])
        self.assertIn(("Informe",rid),[(r[0],r[1]) for r in inbox(self.db,1)])
        update(self.db,1,rid,1,{k:"Ficticio" for k in fields("ORI-14")},True)
        self.assertNotIn(("Informe",rid),[(r[0],r[1]) for r in inbox(self.db,1)])
    def test_metrics(self):
        self.task()
        metrics=dashboard(self.db,1,"2026-10-12")
        self.assertEqual(metrics["Citas pendientes"],1)
        self.assertEqual(metrics["Solicitudes pendientes"],0)

if __name__=="__main__":
    unittest.main()

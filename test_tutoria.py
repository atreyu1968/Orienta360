import unittest
from unittest.mock import patch
from datetime import date
from academic_demo import open_demo
from tutoria import create_activity,activity,finish,activities,add_entity,entities,coordinate,coordination,complete_review
from agenda import worklist
from institucional import statistics

class TutorialTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,group=2):
        return create_activity(self.db,1,"2026-10-12","Actividad de tutoría","Actividad ficticia","Objetivo ficticio","FICTICIO PROFESIONAL",group=group)
    def test_group_scope(self):
        i=self.create()
        self.assertEqual(activity(self.db,1,i)[0][1],2)
        with self.assertRaises(ValueError): self.create(5)
        with self.assertRaises(ValueError): activity(self.db,2,i)
    def test_general_activity(self):
        i=self.create(None)
        self.assertIsNone(activity(self.db,1,i)[0][1])
        self.assertEqual(activities(self.db,1)[0][4],"Departamento")
    def test_agenda_and_finish(self):
        i=self.create()
        self.assertEqual(worklist(self.db,1)[0][:4],("2026-10-12","","Acción tutorial",i))
        finish(self.db,1,i,"2026-10-13","realizada","Valoración ficticia",20)
        self.assertEqual(worklist(self.db,1),[])
        self.assertEqual(activity(self.db,1,i)[1][0][3],20)
        with self.assertRaises(ValueError): finish(self.db,1,i,"2026-10-14","cancelada","Motivo ficticio")
    def test_cancel_no_attendance(self):
        i=self.create()
        with self.assertRaises(ValueError): finish(self.db,1,i,"2026-10-10","cancelada","Motivo",1)
        finish(self.db,1,i,"2026-10-10","cancelada","Motivo")
        self.assertEqual(activity(self.db,1,i)[0][-1],"cancelada")
    def test_entity_validation(self):
        with self.assertRaises(ValueError): add_entity(self.db,"EOEP","Entidad real")
        with self.assertRaises(ValueError): add_entity(self.db,"EOEP","FICTICIO EOEP","real@example.org")
        i=add_entity(self.db,"EOEP","FICTICIO EOEP","DEMO-01")
        self.assertEqual(entities(self.db)[0][0],i)
    def test_individual_coordination_private(self):
        e=add_entity(self.db,"EOEP","FICTICIO EOEP")
        i=coordinate(self.db,1,"2026-10-12",e,"Finalidad ficticia","Reunión","Acuerdo ficticio","FICTICIO PROFESIONAL",1,"2026-11-12")
        row=worklist(self.db,1)[0]
        self.assertEqual(row[:4],("2026-11-12","","Revisión coordinación",i))
        self.assertIsNone(row[4])
        self.assertEqual(row[5],"")
        self.assertEqual(coordination(self.db,1,i)[2],1)
        complete_review(self.db,1,i,"2026-11-12","Seguimiento ficticio")
        self.assertEqual(worklist(self.db,1),[])
        self.assertEqual(self.db.execute("SELECT count(*) FROM coordinacion_demo").fetchone()[0],2)
        with self.assertRaises(ValueError): complete_review(self.db,1,i,"2026-11-13","Repetición")
    def test_institutional_coordination(self):
        e=add_entity(self.db,"Servicios sociales","FICTICIO SERVICIO")
        i=coordinate(self.db,1,"2026-10-12",e,"Finalidad","Reunión","Acuerdos","FICTICIO PROFESIONAL")
        self.assertIsNone(coordination(self.db,1,i)[2])
    def test_statistics_realized_period(self):
        i=self.create()
        finish(self.db,1,i,"2026-11-12","realizada","Valoración",20)
        s=statistics(self.db,1,"2026-11-01","2026-11-30")["totales"]
        self.assertEqual(s["Actividades tutoriales realizadas"],1)
        self.assertEqual(s["Actividades tutoriales previstas para el periodo"],0)
        self.assertEqual(s["Participaciones registradas en actividades tutoriales"],20)
    def test_future_coordination_rejected(self):
        e=add_entity(self.db,"EOEP","FICTICIO EOEP")
        with self.assertRaises(ValueError): coordinate(self.db,1,"2099-01-01",e,"Finalidad","Reunión","Acuerdo","FICTICIO PROFESIONAL")

if __name__=="__main__":
    unittest.main()

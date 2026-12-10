import unittest
from academic_demo import open_demo
from academic_admin import transfer
from neae import create,update,get,listing,measures
from agenda import worklist,dashboard
from diversidad import create_measure
from informes import new_report,fields,update as review_report
from psicopedagogia_aux import PROP

class NeaeTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,**kw):
        v=dict(state="seguimiento",external="DEMO-001",needs="Necesidad ficticia",
          response="Apoyo ficticio",owner="FICTICIO PROFESIONAL",review="2026-12-01",basis="Fecha de ejemplo acordada")
        v.update(kw)
        return create(self.db,1,1,"2026-10-12",**v)
    def test_create(self):
        nid=self.create()
        row,events=get(self.db,1,nid)
        self.assertEqual(row[2],"seguimiento")
        self.assertEqual(len(events),1)
    def test_needs_document(self):
        with self.assertRaises(ValueError):
            self.create(external="")
        self.create(state="pendiente_documentacion",external="")
    def test_no_duplicate(self):
        self.create()
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.create()
    def test_invalid_review(self):
        for kw in (dict(review="2026-10-11"),dict(basis=""),dict(review=""),dict(external="REAL")):
            with self.assertRaises(ValueError):
                self.create(**kw)
    def test_internal_report(self):
        transfer(self.db,1,2,1,"2026-10-11")
        rid=new_report(self.db,1,1,"2026-10-12",PROP,{k:"" for k in fields(PROP)})
        with self.assertRaises(ValueError):
            self.create(report=rid,external="")
        review_report(self.db,1,rid,1,{k:"Texto ficticio" for k in fields(PROP)},True)
        nid=self.create(report=rid,external="")
        self.assertEqual(get(self.db,1,nid)[0][3],rid)
    def test_agenda(self):
        nid=self.create()
        self.assertEqual(worklist(self.db,1,"2026-11-30"),[])
        aviso=worklist(self.db,1)[0]
        self.assertEqual(aviso[2],"Revisión NEAE")
        self.assertIsNone(aviso[4])
        self.assertEqual(aviso[5],"")
        self.assertEqual(dashboard(self.db,1,"2026-12-02")["Revisiones vencidas"],1)
        update(self.db,1,nid,"2026-12-01","Cierre ficticio","cerrado",external="DEMO-001",
          needs="Necesidad ficticia",response="Apoyo ficticio",owner="FICTICIO PROFESIONAL")
        self.assertEqual(worklist(self.db,1),[])
        self.assertEqual(len(get(self.db,1,nid)[1]),2)
    def test_measures(self):
        nid=self.create()
        mid=create_measure(self.db,1,1,"2026-10-12","Apoyo educativo","Barrera","Objetivo","Acción","Responsable")
        self.assertEqual(measures(self.db,1,nid)[0][0],mid)
    def test_course_owner(self):
        nid=self.create()
        self.assertEqual(listing(self.db,2),[])
        with self.assertRaises(ValueError):
            get(self.db,99,nid)

if __name__=="__main__":
    unittest.main()

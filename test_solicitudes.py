import unittest
from academic_demo import open_demo
from expediente import new_action,follow_up
from solicitudes import new_request,requests,request_events,transition,add_representative,representatives,add_sample_attachment,attachments,read_attachment

class RequestTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self):
        return new_request(self.db,1,1,"2026-10-12","Tutoría","Motivo ficticio","Preferente")
    def test_request(self):
        sid=self.create()
        self.assertEqual(requests(self.db,1)[0][0],sid)
        self.assertEqual(request_events(self.db,1,sid)[0][1],"recibida")
    def test_lifecycle(self):
        sid=self.create()
        transition(self.db,1,sid,"2026-10-13","en_revision","Revisión ficticia")
        iid=new_action(self.db,1,1,"2026-10-14","Valoración inicial","Objetivo ficticio")
        transition(self.db,1,sid,"2026-10-14","en_intervencion","Vinculación",iid)
        with self.assertRaises(ValueError):
            transition(self.db,1,sid,"2026-10-15","cerrada","Cierre")
        follow_up(self.db,1,iid,"2026-10-15","Cierre ficticio",True)
        transition(self.db,1,sid,"2026-10-15","cerrada","Cierre")
        self.assertEqual(requests(self.db,1)[0][7],"cerrada")
        self.assertEqual(len(request_events(self.db,1,sid)),4)
    def test_invalid_transition(self):
        sid=self.create()
        with self.assertRaises(ValueError):
            transition(self.db,1,sid,"2026-10-13","cerrada","Cierre")
        self.assertEqual(len(request_events(self.db,1,sid)),1)
    def test_wrong_owner(self):
        sid=self.create()
        with self.assertRaises(ValueError):
            transition(self.db,2,sid,"2026-10-13","en_revision","Nota")
        self.assertEqual(request_events(self.db,2,sid),[])
    def test_date(self):
        with self.assertRaises(ValueError):
            new_request(self.db,1,1,"2026-09-01","Tutoría","Motivo")
    def test_archive(self):
        sid=self.create()
        transition(self.db,1,sid,"2026-10-13","archivada","Duplicidad ficticia")
        self.assertEqual(len(requests(self.db,1,status="archivada")),1)
    def test_representative(self):
        add_representative(self.db,1,"FICTICIO REPRESENTANTE","Tutor legal","pendiente")
        self.assertEqual(representatives(self.db,1)[0][3],"pendiente")
    def test_sample(self):
        did=add_sample_attachment(self.db,1,1,"2026-10-13")
        self.assertIn(b"FICTICIO",read_attachment(self.db,1,did))
        self.assertEqual(len(attachments(self.db,1)),1)
        with self.assertRaises(ValueError):
            read_attachment(self.db,2,did)
    def test_corruption(self):
        did=add_sample_attachment(self.db,1,1,"2026-10-13")
        with self.db:
            self.db.execute("UPDATE adjuntos SET contenido=? WHERE id=?",(b"alterado",did))
        with self.assertRaises(ValueError):
            read_attachment(self.db,1,did)

if __name__=="__main__":
    unittest.main()

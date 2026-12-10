import unittest
from academic_demo import open_demo
from academic_admin import transfer
from informes import fields,new_report,get,update,preview_text,render
from psicopedagogia_aux import PIP,PROP,DICT,UPDATE,previous_reports

class PsychoTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def eso(self):
        transfer(self.db,1,2,1,"2026-10-11")
    def create(self,code,day="2026-11-12",**kw):
        return new_report(self.db,1,1,day,code,{k:"" for k in fields(code)},**kw)
    def reviewed(self,code=PROP,day="2026-11-12",**kw):
        rid=self.create(code,day,**kw)
        update(self.db,1,rid,1,{k:"Contenido ficticio de ejemplo" for k in fields(code)},True)
        return rid
    def test_models(self):
        self.eso()
        for code in (PIP,PROP,DICT):
            rid=self.create(code)
            self.assertEqual(get(self.db,1,rid)["estado"],"borrador")
            self.assertIn("boc/2010/181/002.html",preview_text(get(self.db,1,rid)))
            self.assertIn("no emite dictamen",preview_text(get(self.db,1,rid)))
    def test_stage_restricted(self):
        with self.assertRaises(ValueError):
            self.create(PIP)
    def test_requires_previous(self):
        self.eso()
        with self.assertRaises(ValueError):
            self.create(UPDATE)
    def test_reject_draft_or_pip(self):
        self.eso()
        draft=self.create(PROP)
        pip=self.reviewed(PIP)
        for rid in (draft,pip,999):
            with self.assertRaises(ValueError):
                self.create(UPDATE,previous_id=rid)
    def test_chain(self):
        self.eso()
        initial=self.reviewed(DICT)
        updated=self.reviewed(UPDATE,"2026-11-20",previous_id=initial)
        again=self.create(UPDATE,"2026-11-22",previous_id=updated)
        p=get(self.db,1,again)["contenido"]["informe_previo"]
        self.assertEqual(p["id"],updated)
        self.assertEqual(p["inicial_id"],initial)
        self.assertEqual(len(previous_reports(self.db,1)),2)
    def test_future_previous(self):
        self.eso()
        initial=self.reviewed(PROP,"2026-11-20")
        with self.assertRaises(ValueError):
            self.create(UPDATE,previous_id=initial)
    def test_no_draft_export(self):
        self.eso()
        rid=self.create(DICT)
        with self.assertRaises(ValueError):
            render(get(self.db,1,rid),"odt")
    def test_reviewed_export(self):
        self.eso()
        rid=self.reviewed(DICT)
        self.assertTrue(render(get(self.db,1,rid),"odt").startswith(b"PK"))

if __name__=="__main__":
    unittest.main()

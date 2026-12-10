import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from academic_demo import open_demo
from expediente import new_action
from informes import fields,new_report,get,action_sources
from originales import ORIGINALS,source,versions,download_one

class OriginalTests(unittest.TestCase):
    def test_explicit_download(self):
        with tempfile.TemporaryDirectory() as tmp, patch("originales.fetch") as fetch:
            with self.assertRaises(ValueError):
                download_one(tmp,"DIV-3B")
            fetch.assert_not_called()
    def test_integrity_versions(self):
        with tempfile.TemporaryDirectory() as tmp, patch("originales.fetch") as fetch:
            fetch.return_value=(b"%PDF-1.4\nexample A",source("DIV-3B"))
            first=download_one(tmp,"DIV-3B",True)
            self.assertEqual(len(versions(tmp,"DIV-3B")),1)
            fetch.return_value=(b"%PDF-1.4\nexample B",source("DIV-3B"))
            second=download_one(tmp,"DIV-3B",True)
            self.assertNotEqual(first,second)
            self.assertEqual(len(versions(tmp,"DIV-3B")),2)
            first.write_bytes(b"alterado")
            self.assertEqual(len(versions(tmp,"DIV-3B")),1)
    def test_nonpdf(self):
        with tempfile.TemporaryDirectory() as tmp, patch("originales.fetch",return_value=(b"<html>",source("DIV-3B"))):
            with self.assertRaises(ValueError):
                download_one(tmp,"DIV-3B",True)
            self.assertEqual(list(Path(tmp).iterdir()),[])
    def test_sources(self):
        self.assertEqual(len(ORIGINALS),6)
        self.assertTrue(all(source(c).startswith("https://www.gobiernodecanarias.org/") for c in ORIGINALS))

class ReuseTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
        self.iid=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio","Resumen ficticio","Acuerdos ficticios","2026-11-12")
    def create(self,code="ORI-04",iid=None):
        return new_report(self.db,1,1,"2026-10-13",code,{k:"" for k in fields(code)},source_action=self.iid if iid is None else iid)
    def test_reuse(self):
        self.assertEqual(action_sources(self.db,1,1)[0][0],self.iid)
        rid=self.create()
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["origen_actuacion"],self.iid)
        self.assertEqual(p["campos"]["Motivo y objetivo"],"Objetivo ficticio")
        self.assertEqual(p["campos"]["Seguimiento"],"Revisión prevista: 2026-11-12")
    def test_reject_incompatible(self):
        with self.assertRaises(ValueError):
            self.create("ORI-05")
        with self.assertRaises(ValueError):
            self.create(iid=999)
        self.assertEqual(self.db.execute("SELECT count(*) FROM informes_demo").fetchone()[0],0)

if __name__=="__main__":
    unittest.main()

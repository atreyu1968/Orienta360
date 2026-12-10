import unittest
from io import BytesIO
from academic_demo import open_demo
from informes import TEMPLATES,fields,new_report,listing,get,update,preview_text,render
from academic_admin import transfer

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def create(self,code="ORI-14"):
        return new_report(self.db,1,1,"2026-10-12",code,{k:"" for k in fields(code)})
    def completed(self,code):
        return {k:"Texto ficticio de ejemplo: áéíóú ñ. & < >" for k in fields(code)}
    def test_templates(self):
        self.assertEqual(len(TEMPLATES),9)
        for code in TEMPLATES:
            self.create(code)
        self.assertEqual(len(listing(self.db,1)),9)
    def test_official_blocked(self):
        with self.assertRaises(ValueError):
            fields("DIV-3B")
    def test_review_requires_fields(self):
        rid=self.create()
        with self.assertRaises(ValueError):
            update(self.db,1,rid,1,{k:"" for k in fields("ORI-14")},True)
        self.assertEqual(get(self.db,1,rid)["estado"],"borrador")
    def test_revision_and_lock(self):
        rid=self.create()
        values=self.completed("ORI-14")
        update(self.db,1,rid,1,values)
        with self.assertRaises(ValueError):
            update(self.db,1,rid,1,values)
        update(self.db,1,rid,2,values,True)
        with self.assertRaises(ValueError):
            update(self.db,1,rid,3,values)
    def test_owner(self):
        rid=self.create()
        with self.assertRaises(ValueError):
            get(self.db,99,rid)
    def test_snapshot(self):
        rid=self.create()
        transfer(self.db,1,2,3,"2026-11-02")
        self.assertEqual(get(self.db,1,rid)["contenido"]["grupo"],"A")
    def test_no_draft_export(self):
        rid=self.create()
        with self.assertRaises(ValueError):
            render(get(self.db,1,rid),"pdf")
    def test_exports(self):
        from docx import Document
        rid=self.create()
        update(self.db,1,rid,1,self.completed("ORI-14"),True)
        report=get(self.db,1,rid)
        self.assertIn("NO OFICIAL",preview_text(report))
        self.assertTrue(render(report,"pdf").startswith(b"%PDF-"))
        doc=Document(BytesIO(render(report,"docx")))
        self.assertIn("NO OFICIAL",doc.sections[0].header.paragraphs[0].text)
        self.assertTrue(any("Texto ficticio" in p.text for p in doc.paragraphs))

    def test_odt(self):
        from zipfile import ZipFile, ZIP_STORED
        from xml.etree import ElementTree as ET
        rid=self.create()
        update(self.db,1,rid,1,self.completed("ORI-14"),True)
        with ZipFile(BytesIO(render(get(self.db,1,rid),"odt"))) as z:
            self.assertEqual(z.infolist()[0].filename,"mimetype")
            self.assertEqual(z.infolist()[0].compress_type,ZIP_STORED)
            self.assertEqual(z.read("mimetype"),b"application/vnd.oasis.opendocument.text")
            self.assertIsNone(z.testzip())
            for path in ("content.xml","styles.xml","META-INF/manifest.xml"):
                ET.fromstring(z.read(path))
            root=ET.fromstring(z.read("content.xml"))
            content=" ".join(root.itertext())
            self.assertIn("NO OFICIAL",content)
            self.assertIn("áéíóú ñ. & < >",content)

if __name__=="__main__":
    unittest.main()

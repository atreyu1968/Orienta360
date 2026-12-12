import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree
from structured_reports import TITLES,empty_payload,field_values
from report_export import preview,export_file,FORMATS

class ExportTests(unittest.TestCase):
    def test_all_formats(self):
        with TemporaryDirectory() as tmp:
            for i,(code,title) in enumerate(TITLES.items(),1):
                payload=empty_payload(code)
                payload["campos"]={k:field_values(code,k)[1] for k in payload["campos"]}
                report={"id":i,"titulo":title,"estado":"revisado","revision":3,"contenido":payload,
                    "contexto":{"nombre":"FICTICIO 001","apellidos":"PRUEBA","cial":"Z00Z00001A",
                    "curso_inicio":2026,"curso_fin":2027,"ensenanza":"ESO","nivel":"2","grupo":"A",
                    "autor":"demo0","centro":"FICTICIO IES DEMO","centro_codigo":"DEMO-0001","capturado":"2026-12-12T10:00:00+00:00"}}
                self.assertIn("Z00Z00001A",preview(report))
                self.assertIn("NO OFICIAL",preview(report))
                for fmt in FORMATS:
                    p=Path(tmp)/f"{i}.{fmt}"
                    self.assertGreater(export_file(report,fmt,p),100)
                    original=p.read_bytes()
                    if fmt=="pdf":
                        self.assertTrue(original.startswith(b"%PDF-"))
                    else:
                        with ZipFile(p) as z:
                            doc="word/document.xml" if fmt=="docx" else "content.xml"
                            xml=z.read(doc)
                            ElementTree.fromstring(xml)
                            self.assertIn(b"Z00Z00001A",xml)
                    with self.assertRaises(FileExistsError):
                        export_file(report,fmt,p)
                    self.assertEqual(p.read_bytes(),original)
                with self.assertRaises(ValueError):
                    preview(dict(report,estado="borrador"))
                with self.assertRaises(ValueError):
                    preview(dict(report,contexto=None))

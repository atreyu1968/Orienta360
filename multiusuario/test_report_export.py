import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree
from structured_reports import TITLES,empty_payload,field_values
from report_export import preview,export_file,FORMATS,document_bytes
from pdf_memory import MemoryPDF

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
                        with MemoryPDF(original) as pdf:
                            self.assertGreaterEqual(pdf.count,1)
                            for index in range(pdf.count):
                                image=pdf.image(index,0.75)
                                try:
                                    self.assertGreater(image.width,400)
                                    self.assertGreater(image.height,500)
                                    self.assertIsNotNone(image.getbbox())
                                finally:
                                    image.close()
                            with self.assertRaises(ValueError):
                                pdf.image(pdf.count)
                            with self.assertRaises(ValueError):
                                pdf.image(0,4)
                        with self.assertRaises(ValueError):
                            pdf.image(0)
                    else:
                        with ZipFile(p) as z:
                            doc="word/document.xml" if fmt=="docx" else "content.xml"
                            xml=z.read(doc)
                            ElementTree.fromstring(xml)
                            self.assertIn(b"Z00Z00001A",xml)
                            if fmt=="docx":
                                footer=z.read("word/footer1.xml")
                                self.assertIn(b"PAGE",footer)
                                self.assertIn(b"11906",xml)  # A4 width in twips
                            else:
                                styles=z.read("styles.xml")
                                self.assertIn(b"text:page-number",styles)
                                self.assertIn(b'fo:page-width="21cm"',styles)
                                self.assertIn(b"<style:header>",styles)
                    with self.assertRaises(FileExistsError):
                        export_file(report,fmt,p)
                    self.assertEqual(p.read_bytes(),original)
                with self.assertRaises(ValueError):
                    preview(dict(report,estado="borrador"))
                with self.assertRaises(ValueError):
                    preview(dict(report,contexto=None))

    def test_print_geometry(self):
        from print_windows import fit_rect
        self.assertEqual(fit_rect((600,800),(1200,1600)),(0,0,1200,1600))
        self.assertEqual(fit_rect((600,800),(1600,1200)),(350,0,1250,1200))
        self.assertEqual(fit_rect((800,600),(1200,1600)),(0,350,1200,1250))
        with self.assertRaises(ValueError):
            fit_rect((0,100),(500,500))

    def test_branding(self):
        import base64,hashlib
        from io import BytesIO
        from PIL import Image
        from branding import normalize,historical_logos,SIZE
        from document_renderer import render_document
        buf=BytesIO()
        Image.new("RGB",(300,100),"#24496c").save(buf,format="PNG")
        logo=normalize(buf.getvalue())
        with Image.open(BytesIO(logo)) as im:
            self.assertEqual(im.size,SIZE)
        ctx={"logo_gobierno":base64.b64encode(logo).decode(),
             "logo_gobierno_sha256":hashlib.sha256(logo).hexdigest(),
             "logo_centro":base64.b64encode(logo).decode(),
             "logo_centro_sha256":hashlib.sha256(logo).hexdigest()}
        logos=historical_logos(ctx)
        self.assertEqual(set(logos),{"gobierno","centro"})
        with self.assertRaises(ValueError):
            historical_logos(dict(ctx,logo_centro_sha256="0"*64))
        self.assertEqual(historical_logos({}),{})
        for fmt in FORMATS:
            data=render_document("Informe DEMO",[(f"Apartado {i}","Contenido ficticio") for i in range(35)],fmt,logos)
            if fmt=="pdf":
                with MemoryPDF(data) as doc:
                    self.assertGreater(doc.count,1)
                    for i in range(doc.count):
                        page=doc.image(i)
                        try:
                            # Logo azul en el encabezado, en ambas páginas.
                            self.assertEqual(page.getpixel((95,42)),(36,73,108))
                        finally:
                            page.close()
            else:
                with ZipFile(BytesIO(data)) as archive:
                    if fmt=="docx":
                        self.assertTrue(any(x.startswith("word/media/") for x in archive.namelist()))
                        self.assertEqual(archive.read("word/header1.xml").count(b"<w:drawing>"),2)
                    else:
                        self.assertEqual(archive.read("Pictures/gobierno.png"),logo)
                        self.assertEqual(archive.read("Pictures/centro.png"),logo)
                        ElementTree.fromstring(archive.read("styles.xml"))
                        self.assertIn(b"Pictures/centro.png",archive.read("META-INF/manifest.xml"))

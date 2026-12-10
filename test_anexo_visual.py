import unittest
from io import BytesIO
from hashlib import sha256
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import pypdfium2 as pdfium
from anexo_visual import render,values,CODE,load_original,APPROVED_SOURCE_SHA256
from configuracion import COMPETENCIAS

def fixture():
    # PDF sintético, sin logos ni textos oficiales completos. No valida alineación real.
    b=BytesIO()
    c=canvas.Canvas(b,pagesize=A4)
    c.drawString(120,670,"ANEXO 3B 2026-2027 IDONEIDAD")
    c.drawString(120,560,"CCL CP STEM CD CPSAA CC CE CCEC")
    c.drawString(125,480,"PRIMER AÑO")
    c.drawString(125,463,"SEGUNDO AÑO")
    c.drawString(50,40,"CERTIFICACION FICTICIA EXCLUIDA")
    c.save()
    return b.getvalue()

def report():
    return dict(codigo=CODE,estado="revisado",id=1,contenido=dict(
      curso="2026-2027",cial="Z00Z00001Z",nombre="FICTICIO UNO",apellidos="PRUEBA",grupo="A",nivel=3,
      campos={**{k:"AD" for k in COMPETENCIAS},"Tutor/a (ficticio)":"FICTICIO TUTOR",
      "Año de PDC determinado por equipo docente":"Primer año"}))

class VisualTests(unittest.TestCase):
    def test_render_fixture(self):
        data=fixture()
        digest=sha256(data).hexdigest()
        payload=render(data,digest,report())
        self.assertTrue(payload.startswith(b"%PDF-"))
        self.assertEqual(sha256(data).hexdigest(),digest)
        doc=pdfium.PdfDocument(payload)
        try:
            self.assertEqual(len(doc),1)
            page=doc[0]
            try:
                tp=page.get_textpage()
                try: text=tp.get_text_range()
                finally: tp.close()
                self.assertIn("SIN VALIDEZ",text)
                self.assertIn("FICTICIO UNO PRUEBA",text)
                self.assertNotIn("CERTIFICACION FICTICIA",text)
            finally: page.close()
        finally: doc.close()
    def test_unreviewed_original_blocked(self):
        data=fixture()
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"source.pdf"
            path.write_bytes(data)
            with patch("anexo_visual.versions",return_value=[({"sha256":sha256(data).hexdigest()},path)]):
                with self.assertRaisesRegex(ValueError,"no cotejada"): load_original(tmp)
    def test_reviewed_source_hash_shape(self):
        self.assertRegex(APPROVED_SOURCE_SHA256,r"^[0-9a-f]{64}$")
    def test_wrong_hash(self):
        with self.assertRaises(ValueError): render(fixture(),"0"*64,report())
    def test_draft(self):
        r=report();r["estado"]="borrador"
        with self.assertRaises(ValueError): values(r)
    def test_wrong_code(self):
        r=report();r["codigo"]="ORI-04"
        with self.assertRaises(ValueError): values(r)
    def test_non_synthetic(self):
        r=report();r["contenido"]["nombre"]="Alumno real"
        with self.assertRaises(ValueError): values(r)
    def test_incomplete_choice(self):
        r=report();r["contenido"]["campos"]["CD"]=""
        with self.assertRaises(ValueError): values(r)
    def test_overlong_field(self):
        r=report();r["contenido"]["campos"]["Tutor/a (ficticio)"]="FICTICIO "+"W"*100
        d=fixture()
        with self.assertRaises(ValueError): render(d,sha256(d).hexdigest(),r)
    def test_wrong_template(self):
        b=BytesIO()
        c=canvas.Canvas(b,pagesize=A4)
        c.drawString(100,100,"Plantilla diferente")
        c.save()
        d=b.getvalue()
        with self.assertRaises(ValueError): render(d,sha256(d).hexdigest(),report())

if __name__=="__main__":
    unittest.main()

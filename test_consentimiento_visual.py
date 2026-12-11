import unittest
from io import BytesIO
from hashlib import sha256
from copy import deepcopy
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from consentimiento_visual import values,render
from auditoria_consentimiento import sample

def fixture():
    b=BytesIO();c=canvas.Canvas(b,pagesize=A4)
    for i,anchor in enumerate(("ANEXO VIII","CONSENTIMIENTO INFORMADO","NO CONSIENTE","REGISTRO DE ENTRADA")):
        c.drawString(120,670-i*16,anchor)
    c.save();return b.getvalue()

class ConsentTests(unittest.TestCase):
    def test_choice_never_used(self):
        data=fixture();digest=sha256(data).hexdigest()
        for second in (False,True):
            inputs=[sample(c,second) for c in ("Pendiente","Consiente","No consiente")]
            self.assertEqual(values(inputs[0]),values(inputs[1]))
            self.assertEqual(values(inputs[1]),values(inputs[2]))
            self.assertEqual(render(data,digest,inputs[0],audit=True),render(data,digest,inputs[2],audit=True))
    def test_no_second_invented(self):
        self.assertEqual(values(sample())["representante2"],"")
        self.assertEqual(values(sample())["dni2"],"")
    def test_second_pair_required(self):
        r=sample();r["contenido"]["campos"]["DNI de prueba 2"]="DEMO-002"
        with self.assertRaises(ValueError):values(r)
    def test_no_real_identification(self):
        r=sample();r["contenido"]["campos"]["DNI de prueba 1"]="12345678Z"
        with self.assertRaises(ValueError):values(r)
    def test_no_extra_fields(self):
        r=sample();r["contenido"]["campos"]["Firma"]="FICTICIO FIRMA"
        with self.assertRaises(ValueError):values(r)
    def test_only_reviewed(self):
        r=sample();r["estado"]="borrador"
        with self.assertRaises(ValueError):values(r)
    def test_unapproved_source(self):
        data=fixture()
        with self.assertRaises(ValueError):render(data,sha256(data).hexdigest(),sample())
    def test_wrong_hash(self):
        with self.assertRaises(ValueError):render(fixture(),"0"*64,sample(),audit=True)
if __name__=="__main__":unittest.main()

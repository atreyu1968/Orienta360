import unittest
from io import BytesIO
from hashlib import sha256
from copy import deepcopy
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from anexos_acuerdo_visual import render,values,load_original,MODELS
from auditoria_original_acuerdos import sample,page_image

def fixture(code):
    b=BytesIO()
    c=canvas.Canvas(b,pagesize=A4)
    for i,anchor in enumerate(MODELS[code]["anchors"]):
        c.drawString(120,670-i*16,anchor)
    c.drawString(50,40,"CERTIFICACION FICTICIA EXCLUIDA")
    c.save()
    return b.getvalue()

class AgreementTests(unittest.TestCase):
    def test_examples(self):
        for code,choice in (("DIV-3A",None),("DIV-3C","Primer año"),("DIV-3C","Segundo año")):
            data=fixture(code);digest=sha256(data).hexdigest()
            out=render(data,digest,sample(code,choice),audit=True)
            _,raw=page_image(out)
            for s in ("SIN VALIDEZ","FICTICIO UNO PRUEBA","DEMO-DOMICILIO","DEMO-MUNICIPIO","NO FIRMAR NI TRAMITAR",digest):
                self.assertIn(s,raw)
            self.assertNotIn("CERTIFICACION FICTICIA",raw)
    def test_unapproved_default(self):
        data=fixture("DIV-3A")
        with self.assertRaises(ValueError):render(data,sha256(data).hexdigest(),sample("DIV-3A"))
        with self.assertRaises(ValueError):load_original(".", "DIV-3C")
    def test_wrong_digest(self):
        with self.assertRaises(ValueError):render(fixture("DIV-3A"),"0"*64,sample("DIV-3A"),audit=True)
    def test_wrong_original(self):
        data=fixture("DIV-3A")
        with self.assertRaises(ValueError):render(data,sha256(data).hexdigest(),sample("DIV-3C","Primer año"),audit=True)
    def test_only_reviewed(self):
        r=sample("DIV-3A");r["estado"]="borrador"
        with self.assertRaises(ValueError):values(r)
    def test_synthetic_required(self):
        for k,v in (("nombre","Alumno real"),("cial","A00A12345Z"),("curso","2027-2028")):
            r=sample("DIV-3A");r["contenido"][k]=v
            with self.assertRaises(ValueError):values(r)
    def test_manual_choice(self):
        with self.assertRaises(ValueError):values(sample("DIV-3C",""))
    def test_no_extra_fields_or_real_identification(self):
        for key,value in (("Firma","Firma ficticia"),("DNI de prueba","12345678Z"),("Domicilio de notificación ficticio","Calle real"),("Lugar de firma previsto","Municipio real")):
            r=sample("DIV-3A");r["contenido"]["campos"][key]=value
            with self.assertRaises(ValueError):values(r)
    def test_overlong(self):
        data=fixture("DIV-3A");r=sample("DIV-3A");r["contenido"]["campos"]["Director/a (ficticio)"]="FICTICIO "+"W"*150
        with self.assertRaises(ValueError):render(data,sha256(data).hexdigest(),r,audit=True)
if __name__=="__main__":unittest.main()

import unittest
from auditoria_original_eoep import candidates,INDEX
def html(year="2026-2027",extra=""):
    return f"""<h2>Instrucciones curso {year}</h2>
    <a href="/publico/viii.pdf">Anexo VIII. Consentimiento informado.</a>
    <a href="/publico/ix.pdf">Anexo IX. Acta para informar sobre el nivel competencial y referente curricular</a>{extra}"""
class EoepSourceTests(unittest.TestCase):
    def test_current(self):
        current,found=candidates(INDEX,html())
        self.assertTrue(current)
        self.assertEqual(set(found),{"EOEP-VIII","EOEP-IX"})
        self.assertEqual(found["EOEP-VIII"][1],"https://www.gobiernodecanarias.org/publico/viii.pdf")
    def test_old(self):
        self.assertFalse(candidates(INDEX,html("2025-2026"))[0])
    def test_ambiguous(self):
        with self.assertRaises(ValueError):candidates(INDEX,html(extra='<a href="/otro.pdf">Anexo VIII. Consentimiento informado.</a>'))
    def test_external(self):
        with self.assertRaises(ValueError):candidates(INDEX,html().replace("/publico/viii.pdf","https://example.com/viii.pdf"))
    def test_no_pdf(self):
        with self.assertRaises(ValueError):candidates(INDEX,html().replace("ix.pdf","ix.docx"))
if __name__=="__main__":unittest.main()

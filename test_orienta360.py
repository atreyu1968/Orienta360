import unittest
from catalogo import CATALOG, filtered, EOEP
from descargar_originales import discover, allowed, signature_ok
from vault_demo import run

class CatalogTests(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(len(CATALOG),len({x["id"] for x in CATALOG}))
        self.assertEqual(len(CATALOG),78)
    def test_filters(self):
        self.assertEqual(len(filtered(category="EOEP")),9)
        self.assertEqual(len(filtered("PROMECO")),1)
    def test_internal(self):
        self.assertTrue(all(not r["source"] for r in CATALOG if r["kind"]=="Propuesta interna"))
    def test_links(self):
        html='<a href="/anexo.pdf">Anexo I</a><a href="https://evil.example/x.pdf">Anexo II</a><a href="/abc.pdf">Inicio</a>'
        self.assertEqual(list(discover(EOEP,html)),[("Anexo I","https://www.gobiernodecanarias.org/anexo.pdf",".pdf")])
        self.assertFalse(allowed("http://www.gobiernodecanarias.org/x.pdf"))
        self.assertFalse(allowed("https://www.gobiernodecanarias.org.evil.example/x.pdf"))
        self.assertTrue(signature_ok(b"%PDF-1.7",".pdf"))
        self.assertFalse(signature_ok(b"<html>",".pdf"))
    def test_cipher(self):
        self.assertTrue(run("Frase ficticia de prueba 2026"))

if __name__=="__main__":
    unittest.main()

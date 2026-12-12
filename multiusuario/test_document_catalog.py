import unittest
from urllib.parse import urlsplit
from document_catalog import CATALOG,filtered
from document_models import TEMPLATES,ORIGINALS,public_reference

class DocumentCatalogTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(CATALOG),78)
        codes={row["id"] for row in CATALOG}
        self.assertEqual(len(codes),78)
        self.assertEqual(len(TEMPLATES),8)
        self.assertEqual(len(ORIGINALS),6)
        self.assertTrue(set(TEMPLATES)<=codes)
        self.assertTrue(set(ORIGINALS)<=codes)
        for title,fields in TEMPLATES.values():
            self.assertTrue(title and fields)
            self.assertEqual(len(fields),len(set(fields)))
    def test_filter(self):
        self.assertEqual(len(filtered(category="EOEP")),9)
        self.assertEqual([x["id"] for x in filtered("idoneidad","Diversidad")],["DIV-3B"])
        self.assertEqual(filtered("no existe"),[])
    def test_public_sources(self):
        for row in CATALOG:
            for url in (row["source"],public_reference(row["id"])):
                if url:
                    p=urlsplit(url)
                    self.assertEqual((p.scheme,p.hostname),("https","www.gobiernodecanarias.org"))
                    self.assertFalse(p.username or p.password or p.query or p.fragment)
        self.assertIsNone(public_reference("ORI-04"))

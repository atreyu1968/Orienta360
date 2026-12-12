import unittest
from urllib.parse import urlsplit
from document_catalog import CATALOG,filtered
from document_models import TEMPLATES,ORIGINALS,public_reference
from aux_documents import MODELS,definitions,options,validate_definition

class DocumentCatalogTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(CATALOG),78)
        codes={row["id"] for row in CATALOG}
        self.assertEqual(len(codes),78)
        self.assertEqual(len(TEMPLATES),9)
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

    def test_auxiliary_inventory(self):
        rows=definitions()
        self.assertEqual(len(rows),14)
        self.assertEqual(len({r["id"] for r in rows}),14)
        self.assertFalse(set(MODELS)&{r["id"] for r in CATALOG})
        for row in rows:
            self.assertEqual(row["kind"],"Guía auxiliar no oficial")
            self.assertEqual(urlsplit(row["source"]).hostname,"www.gobiernodecanarias.org")
            self.assertEqual(len(row["fields"]),len(set(row["fields"])))
            self.assertTrue(row["anexo"] and row["cotejo"])
            validate_definition(row["id"],dict.fromkeys(row["fields"],""))
            with self.assertRaises(ValueError):
                validate_definition(row["id"],{},True)
    def test_auxiliary_rules(self):
        code="AUX-EOEP-VIII"
        values=dict.fromkeys(MODELS[code][1],"")
        self.assertEqual(options(code,"Opción comunicada para el ejemplo"),("Pendiente","Consiente","No consiente"))
        values["DNI de prueba 1"]="INVALIDO"
        with self.assertRaises(ValueError):
            validate_definition(code,values)
        values["DNI de prueba 1"]="DEMO-001"
        values["Opción comunicada para el ejemplo"]="Automático"
        with self.assertRaises(ValueError):
            validate_definition(code,values)
        self.assertIn("Sin valorar",options("AUX-REF-PDC","Último nivel adecuado CCL"))

    def test_structured_payloads(self):
        from structured_reports import TITLES,empty_payload,validate_payload,VALUES,field_values
        for code,title in TITLES.items():
            content=empty_payload(code)
            validate_payload(title,content)
            with self.assertRaises(ValueError):
                validate_payload(title,content,complete=True)
            content["campos"]={k:field_values(code,k)[1] for k in content["campos"]}
            validate_payload(title,content,complete=True)
            content["version"]=True
            with self.assertRaises(ValueError):
                validate_payload(title,content)
            content["version"]=1
            content["campos"]["Campo no previsto"]=VALUES[1]
            with self.assertRaises(ValueError):
                validate_payload(title,content)

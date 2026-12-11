import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from laboratorio_plantillas import request,validate,save_reviewed,approved,fill_approved,SLOT,digest

def sample():
    return {"schema":1,"topic":"coordinacion-04","style":"Narrativo","templates":[
      "En relación con los acuerdos se recoge la siguiente información:\n"+SLOT,
      "Respecto a los acuerdos registrados cabe señalar:\n"+SLOT,
      "Información documentada sobre los acuerdos:\n"+SLOT]}
def raw(data=None):return json.dumps(sample() if data is None else data,ensure_ascii=False)

class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"resources"
    def save(self):
        return save_reviewed(self.root,raw(),"coordinacion-04","Narrativo",3,confirmed=True)
    def test_request_closed_parameters(self):
        p=request("coordinacion-04","Narrativo",3)
        self.assertIn("acuerdos adoptados",p)
        self.assertIn(SLOT,p)
        for args in (("Z00Z00001Z","Narrativo",3),("coordinacion-04","FICTICIO PRUEBA",3),("coordinacion-04","Narrativo",42)):
            with self.assertRaises(ValueError):request(*args)
    def test_exact_schema(self):
        self.assertEqual(validate(raw(),"coordinacion-04","Narrativo",3),sample())
        for data in (sample()|{"alumno":"FICTICIO"},sample()|{"schema":True},sample()|{"topic":"otros"}):
            with self.assertRaises(ValueError):validate(raw(data))
    def test_duplicate_keys_and_invalid_json(self):
        for text in ('{"schema":1,"schema":1}',"JSON: {}","{"*2000):
            with self.assertRaises(ValueError):validate(text)
    def test_no_missing_or_multiple_slots(self):
        for text in ("Texto genérico",SLOT+" Texto:"+SLOT,"Texto genérico:\n"+SLOT+" añadido"):
            d=sample();d["templates"][0]=text
            with self.assertRaises(ValueError):validate(raw(d))
    def test_disallowed_chars_and_length(self):
        for prefix in ("Identificador Z00Z00001Z","Visite https://ejemplo.test","<script>alert</script>","Texto\u202e invertido","X"*181):
            d=sample();d["templates"][0]=prefix+":\n"+SLOT
            with self.assertRaises(ValueError):validate(raw(d))
    def test_duplicates_and_mismatch(self):
        d=sample();d["templates"][1]=d["templates"][0]
        with self.assertRaises(ValueError):validate(raw(d))
        with self.assertRaises(ValueError):validate(raw(),"registro-01","Narrativo",3)
        with self.assertRaises(ValueError):validate(raw(),"coordinacion-04","Narrativo",5)
    def test_review_required_and_no_overwrite(self):
        with self.assertRaises(ValueError):save_reviewed(self.root,raw(),"coordinacion-04","Narrativo",3)
        p=self.save()
        self.assertEqual(p.name,"coordinacion-04-"+digest(sample())+".json")
        with self.assertRaises(FileExistsError):self.save()
    def test_local_reuse_no_file_changes(self):
        p=self.save()
        before=p.read_bytes()
        self.assertEqual(len(approved(self.root,"Acuerdos")),3)
        self.assertEqual(approved(self.root,"DNI de prueba"),[])
        self.assertEqual(approved(self.root,"Comunicación y lenguaje"),[])
        text=fill_approved(self.root,"Acuerdos",p.name,1,"FICTICIO: dato local 7/12; ñ")
        self.assertTrue(text.endswith("FICTICIO: dato local 7/12; ñ"))
        self.assertEqual(p.read_bytes(),before)
        self.assertNotIn(b"FICTICIO",before)
    def test_tampered_resource_rejected(self):
        p=self.save();d=sample();d["templates"][0]="Introducción modificada:\n"+SLOT
        p.write_text(raw(d),encoding="utf-8")
        self.assertEqual(approved(self.root,"Acuerdos"),[])
        with self.assertRaises(ValueError):fill_approved(self.root,"Acuerdos",p.name,0,"Texto")
    def test_no_network(self):
        with patch("socket.socket",side_effect=AssertionError("Red prohibida")),patch("urllib.request.urlopen",side_effect=AssertionError("Red prohibida")):
            p=self.save()
            self.assertIn(SLOT,request("coordinacion-04","Narrativo",3))
            self.assertIn("Texto local",fill_approved(self.root,"Acuerdos",p.name,0,"Texto local"))
if __name__=="__main__":unittest.main()

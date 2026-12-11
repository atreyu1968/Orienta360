import ast
import unittest
from pathlib import Path
from unittest.mock import patch
from biblioteca_redaccion import TOPICS,INDEX,FIELD_GROUPS,FIELD_INDEX,VARIANTS,topics,fill,counts
from redaccion_local import FIELDS,compose

class LibraryTests(unittest.TestCase):
    def test_complete_field_mapping(self):
        self.assertEqual(set(FIELD_INDEX),set(FIELDS))
        self.assertEqual(sum(map(len,FIELD_GROUPS.values())),len(FIELD_INDEX))
        self.assertTrue(all(topics(k) for k in FIELDS))
    def test_counts_and_unique_ids(self):
        self.assertEqual(len(counts()),12)
        self.assertEqual(sum(counts().values()),136)
        self.assertEqual(len(INDEX),len(TOPICS))
        self.assertEqual(len(TOPICS)*len(VARIANTS),408)
    def test_every_variant_contains_exact_note(self):
        value="FICTICIO: No consta; 7/12; ñ.\nSegunda línea."
        for field in sorted(FIELDS):
            for topic in topics(field):
                texts=[fill(field,topic.id,v,value) for v in VARIANTS]
                self.assertEqual(len(set(texts)),3)
                for text in texts:
                    self.assertTrue(text.endswith(value))
                    self.assertIn(topic.subject.casefold(),text.casefold())
    def test_empty_note_blocked(self):
        t=topics("Acuerdos")[0]
        for v in ("","  ","\n"):
            with self.assertRaises(ValueError): fill("Acuerdos",t.id,VARIANTS[0],v)
    def test_field_and_variant_restrictions(self):
        t=topics("Acuerdos")[0]
        for field,token,variant in (("Comunicación y lenguaje",t.id,VARIANTS[0]),("Propuesta razonada de escolarización",t.id,VARIANTS[0]),("Acuerdos","no-existe",VARIANTS[0]),("Acuerdos",t.id,"inventar")):
            with self.assertRaises(ValueError): fill(field,token,variant,"Texto ficticio")
        self.assertEqual(topics("DNI de prueba"),())
    def test_search_only_in_current_group(self):
        found=topics("Acuerdos","ACUERDOS")
        self.assertTrue(found)
        self.assertTrue(all(t.category=="coordinacion" for t in found))
        self.assertEqual(topics("Acuerdos","comunicación no verbal"),())
    def test_length_and_control_chars(self):
        t=topics("Acuerdos")[0]
        for text in ("X"*3001,"A\x00B"):
            with self.assertRaises(ValueError): fill("Acuerdos",t.id,VARIANTS[0],text)
    def test_no_network_and_composition(self):
        t=topics("Acuerdos")[0]
        with patch("socket.socket",side_effect=AssertionError("Red prohibida")),patch("urllib.request.urlopen",side_effect=AssertionError("Red prohibida")):
            text=fill("Acuerdos",t.id,VARIANTS[0],"Acuerdo ficticio constatado.")
            self.assertIn(text,compose("Acuerdos","Narrativo",text))
    def test_no_network_imports(self):
        tree=ast.parse(Path(__file__).with_name("biblioteca_redaccion.py").read_text(encoding="utf-8"))
        self.assertEqual({n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)},{"dataclasses"})
        self.assertFalse(any(isinstance(n,ast.Import) for n in ast.walk(tree)))

if __name__=="__main__":unittest.main()

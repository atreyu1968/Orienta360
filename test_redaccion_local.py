import ast
import unittest
from pathlib import Path
from unittest.mock import patch
from academic_demo import open_demo
from academic_admin import transfer
from expediente import new_action,follow_up
from informes import new_report,fields,get,update
from redaccion_local import compose,draft,evidence,eligible,fingerprint,permitted
class NarrativeTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
        self.i=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio","Dato de prueba sin inferencias","Acuerdo ficticio")
        follow_up(self.db,1,self.i,"2026-10-13","Nota de evolución ficticia")
        self.rid=new_report(self.db,1,1,"2026-10-14","ORI-04",{k:"" for k in fields("ORI-04")})
        self.report=get(self.db,1,self.rid)
    def make(self,field="Acuerdos",notes=""):
        sources=evidence(self.db,1,1,"2026-10-14","ORI-04",field)
        tokens=[x.token for x in sources]
        text,meta=draft(self.db,1,self.report,field,"Narrativo",notes,tokens)
        return text,{**meta,"notas":notes,"tokens":tokens}
    def test_explicit_and_no_inference(self):
        text,meta=self.make()
        self.assertIn("Acuerdo ficticio",text)
        self.assertNotIn("Dato de prueba sin inferencias",text)
        self.assertNotIn("Objetivo ficticio",text)
        self.assertEqual(len(meta["fuentes"]),1)
    def test_no_evidence_no_output(self):
        with self.assertRaises(ValueError): compose("Acuerdos","Narrativo","")
    def test_manual_exact(self):
        self.assertIn("No consta; 7/12; ñ\nSegunda línea",compose("Motivo","Narrativo","No consta; 7/12; ñ\nSegunda línea"))
    def test_block_fields(self):
        for f in ("Año de PDC determinado por equipo docente","DNI de prueba","Propuesta razonada de escolarización","Conclusiones profesionales y necesidades educativas"):
            self.assertFalse(permitted(f))
        self.assertFalse(eligible("AUX-DIV-3B","Motivo"))
    def test_future_and_other_student(self):
        future=new_action(self.db,1,1,"2026-10-15","Entrevista alumnado","Objetivo posterior","", "Acuerdo posterior")
        tokens=[x.token for x in evidence(self.db,1,1,"2026-10-14","ORI-04","Acuerdos")]
        self.assertNotIn(f"act:{future}:acuerdos",tokens)
        self.assertEqual(evidence(self.db,999,1,"2026-10-14","ORI-04","Acuerdos"),[])
        with self.assertRaises(ValueError): draft(self.db,1,self.report,"Acuerdos","Narrativo","",[f"act:{future}:acuerdos"])
    def test_draft_persists_metadata(self):
        text,spec=self.make(notes="Nota aportada")
        vals=self.report["contenido"]["campos"].copy();vals["Acuerdos"]=text
        update(self.db,1,self.rid,1,vals,narrative={"Acuerdos":spec})
        meta=get(self.db,1,self.rid)["contenido"]["redaccion_local"]["Acuerdos"]
        self.assertEqual(meta["sha256_texto"],fingerprint(text))
        self.assertNotIn("notas",meta)
        self.assertNotIn("tokens",meta)
        update(self.db,1,self.rid,2,vals)
        self.assertIn("Acuerdos",get(self.db,1,self.rid)["contenido"]["redaccion_local"])
        vals["Acuerdos"]="Edición manual"
        update(self.db,1,self.rid,3,vals)
        self.assertNotIn("redaccion_local",get(self.db,1,self.rid)["contenido"])
    def test_stale_source(self):
        text,spec=self.make()
        with self.db:self.db.execute("UPDATE actuaciones_detalle SET acuerdos='Modificación ficticia' WHERE intervencion_id=?",(self.i,))
        vals=self.report["contenido"]["campos"].copy();vals["Acuerdos"]=text
        with self.assertRaises(ValueError): update(self.db,1,self.rid,1,vals,narrative={"Acuerdos":spec})
        self.assertEqual(get(self.db,1,self.rid)["revision"],1)
    def test_limit_no_truncation(self):
        with self.assertRaises(ValueError): compose("Motivo","Narrativo","A"*4000)
    def test_no_network(self):
        with patch("socket.socket",side_effect=AssertionError("Red prohibida")),patch("urllib.request.urlopen",side_effect=AssertionError("Red prohibida")):
            text,_=self.make()
            self.assertIn("Acuerdo ficticio",text)
    def test_engine_imports_allowlist(self):
        tree=ast.parse(Path(__file__).with_name("redaccion_local.py").read_text(encoding="utf-8"))
        self.assertEqual({n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)},{"hashlib","dataclasses"})
        self.assertFalse(any(isinstance(n,ast.Import) for n in ast.walk(tree)))
if __name__=="__main__":unittest.main()

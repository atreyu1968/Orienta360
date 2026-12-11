import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from academic_demo import open_demo
from expediente import new_action
from informes import fields,new_report,get,update
from redaccion_local import draft,compose,fingerprint
from biblioteca_redaccion import fill
from laboratorio_plantillas import save_reviewed,fill_approved
from test_laboratorio_plantillas import raw
from trazabilidad import references,review_rows,history
import institucional

class TraceTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
        self.i=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio","Resumen ficticio","Acuerdo ficticio")
        self.rid=new_report(self.db,1,1,"2026-10-14","ORI-04",{k:"" for k in fields("ORI-04")})
        self.report=get(self.db,1,self.rid)
        self.vals={k:"Nota profesional ficticia" for k in fields("ORI-04")}
    def built_ref(self,note="Acuerdo ficticio de biblioteca"):
        return dict(tipo="biblioteca",tema="coordinacion-04",estilo="Narrativo",nota=note,texto=fill("Acuerdos","coordinacion-04","Narrativo",note))
    def make(self,notes="",refs=()):
        tokens=[f"act:{self.i}:acuerdos"]
        text,meta=draft(self.db,1,self.report,"Acuerdos","Narrativo",notes,tokens)
        self.vals["Acuerdos"]=text
        return {**meta,"notas":notes,"tokens":tokens,"plantillas_pendientes":list(refs)}
    def test_library_metadata_and_no_duplicate_notes(self):
        ref=self.built_ref()
        spec=self.make(ref["texto"],[ref])
        update(self.db,1,self.rid,1,self.vals,narrative={"Acuerdos":spec})
        m=get(self.db,1,self.rid)["contenido"]["redaccion_local"]["Acuerdos"]
        self.assertEqual(m["plantillas"][0]["tema"],"coordinacion-04")
        self.assertEqual(m["plantillas"][0]["sha256_fragmento"],fingerprint(ref["texto"]))
        self.assertNotIn(ref["nota"],json.dumps(m,ensure_ascii=False))
        self.assertNotIn("plantillas_pendientes",m)
    def test_external_resource_reference(self):
        with TemporaryDirectory() as tmp,patch("trazabilidad.resource_root",return_value=Path(tmp)):
            p=save_reviewed(tmp,raw(),"coordinacion-04","Narrativo",3,confirmed=True)
            note="Acuerdo ficticio de recurso"
            text=fill_approved(tmp,"Acuerdos",p.name,1,note)
            ref=dict(tipo="recurso",paquete=p.name,indice=1,nota=note,texto=text)
            spec=self.make(text,[ref])
            update(self.db,1,self.rid,1,self.vals,narrative={"Acuerdos":spec})
            m=get(self.db,1,self.rid)["contenido"]["redaccion_local"]["Acuerdos"]["plantillas"][0]
            self.assertEqual(m["paquete"],p.name)
            self.assertEqual(m["indice"],1)
            self.assertNotIn("nota",m)
    def test_edited_fragment_loses_reference(self):
        ref=self.built_ref()
        self.assertEqual(references("Acuerdos","Texto distinto",[ref]),[])
    def test_modified_template_rejected(self):
        ref=self.built_ref()
        ref["texto"]="Plantilla falsificada"
        with self.assertRaises(ValueError):references("Acuerdos",ref["texto"],[ref])
    def test_persisted_stale_source_blocks_review(self):
        spec=self.make()
        update(self.db,1,self.rid,1,self.vals,narrative={"Acuerdos":spec})
        with self.db:self.db.execute("UPDATE actuaciones_detalle SET acuerdos='Cambio ficticio' WHERE intervencion_id=?",(self.i,))
        report=get(self.db,1,self.rid)
        rows=review_rows(self.db,1,report,self.vals,report["contenido"]["redaccion_local"])
        self.assertEqual(next(r for r in rows if r[0]=="Acuerdos")[1],"Revisar evidencias")
        with self.assertRaises(ValueError):update(self.db,1,self.rid,2,self.vals,review=True)
        self.assertEqual(get(self.db,1,self.rid)["revision"],2)
    def test_unchanged_review_succeeds(self):
        spec=self.make()
        update(self.db,1,self.rid,1,self.vals,narrative={"Acuerdos":spec})
        update(self.db,1,self.rid,2,self.vals,review=True)
        self.assertEqual(get(self.db,1,self.rid)["estado"],"revisado")
    def test_manual_edit_history(self):
        spec=self.make()
        update(self.db,1,self.rid,1,self.vals,narrative={"Acuerdos":spec})
        before=self.vals["Acuerdos"]
        self.vals["Acuerdos"]="Edición ficticia consciente"
        update(self.db,1,self.rid,2,self.vals)
        p=get(self.db,1,self.rid)["contenido"]
        self.assertNotIn("redaccion_local",p)
        item=p["historial_redaccion"][-1]["cambios"][0]
        self.assertEqual(item["antes"],fingerprint(before))
        self.assertEqual(item["despues"],fingerprint(self.vals["Acuerdos"]))
        self.assertTrue(item["procedencia_anterior"])
        self.assertFalse(item["procedencia_actual"])
    def test_institutional_metadata_and_history(self):
        did=institucional.create_document(self.db,1,"plan","2026-09-01","2027-08-31")
        vals={k:"" for k in institucional.keys("plan")}
        text=compose("Objetivos","Narrativo","Objetivo institucional ficticio",limit=5000)
        vals["Objetivos"]=text
        spec=dict(estilo="Narrativo",notas="Objetivo institucional ficticio",sha256_texto=fingerprint(text))
        institucional.save(self.db,1,did,1,vals,narrative={"Objetivos":spec})
        p=institucional.get(self.db,1,did)["contenido"]
        self.assertEqual(p["redaccion_local"]["Objetivos"]["fuentes"],[])
        self.assertEqual(p["historial_redaccion"][-1]["revision"],2)
        self.assertNotIn("notas",p["redaccion_local"]["Objetivos"])
    def test_institutional_rejects_individual_sources(self):
        did=institucional.create_document(self.db,1,"plan","2026-09-01","2027-08-31")
        vals={k:"" for k in institucional.keys("plan")}
        text=compose("Objetivos","Narrativo","Objetivo ficticio",limit=5000)
        vals["Objetivos"]=text
        spec=dict(estilo="Narrativo",notas="Objetivo ficticio",sha256_texto=fingerprint(text),tokens=["act:1:objetivo"])
        with self.assertRaises(ValueError):institucional.save(self.db,1,did,1,vals,narrative={"Objetivos":spec})
    def test_history_bound(self):
        p={"campos":{"Acuerdos":""},"historial_redaccion":[{"revision":n} for n in range(1,101)]}
        log=history(p,{"Acuerdos":"FICTICIO"},{},100,False)
        self.assertEqual(len(log),100)
        self.assertEqual(log[-1]["revision"],101)
        self.assertNotIn("FICTICIO",json.dumps(log))
if __name__=="__main__":unittest.main()

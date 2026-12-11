import unittest
from academic_demo import open_demo
from expediente import new_action,follow_up
from informes import fields,new_report,get,update
from informe_guiado import build,status,validate_application

class GuidedTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
        self.i=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio","Resumen ficticio","Acuerdo ficticio")
        self.rid=new_report(self.db,1,1,"2026-10-14","ORI-04",{k:"" for k in fields("ORI-04")})
        self.report=get(self.db,1,self.rid)
        self.values=self.report["contenido"]["campos"].copy()
    def plan(self,notes="",tokens=()):
        return dict(estilo="Narrativo",notas=notes,tokens=list(tokens))
    def generate(self,plans,values=None,aid=1,report=None):
        v=self.values if values is None else values
        return build(v,set(v),plans,self.db,aid,self.report if report is None else report)
    def test_multiple_sections_and_provenance(self):
        generated=self.generate({"Motivo y objetivo":self.plan(tokens=[f"act:{self.i}:objetivo"]),"Acuerdos":self.plan(tokens=[f"act:{self.i}:acuerdos"])})
        self.assertEqual(len(generated),2)
        self.assertTrue(validate_application(self.values,self.values,generated))
        vals=self.values|{k:v[0] for k,v in generated.items()}
        update(self.db,1,self.rid,1,vals,narrative={k:v[1] for k,v in generated.items()})
        result=get(self.db,1,self.rid)
        self.assertEqual(result["estado"],"borrador")
        self.assertEqual(set(result["contenido"]["redaccion_local"]),set(generated))
        self.assertEqual(result["contenido"]["campos"]["Seguimiento"],"")
    def test_existing_text_protected(self):
        v=self.values|{"Acuerdos":"Texto existente"}
        with self.assertRaises(ValueError):self.generate({"Acuerdos":self.plan("Sustituir")},v)
    def test_wrong_owner(self):
        with self.assertRaises(ValueError):self.generate({"Acuerdos":self.plan("Texto")},aid=99)
    def test_stale_report(self):
        update(self.db,1,self.rid,1,self.values)
        with self.assertRaises(ValueError):self.generate({"Acuerdos":self.plan("Texto")})
    def test_manual_field(self):
        v={"Objetivos":"","Decisión de escolarización":""}
        self.assertEqual(status(v,set(v)),{"Objetivos":"Pendiente","Decisión de escolarización":"Manual"})
        with self.assertRaises(ValueError):build(v,set(v),{"Decisión de escolarización":self.plan("Texto")})
    def test_institutional_no_individual_sources(self):
        v={"Objetivos":"","Coordinación":"Ya escrito"}
        with self.assertRaises(ValueError):build(v,set(v),{"Objetivos":self.plan(tokens=["act:1:objetivo"])})
        g=build(v,set(v),{"Objetivos":self.plan("Objetivo institucional ficticio")})
        self.assertEqual(g["Objetivos"][1]["estilo"],"Narrativo")
        self.assertNotIn("fuentes",g["Objetivos"][1])
        self.assertTrue(validate_application(v,v,g))
    def test_changed_editor(self):
        g=self.generate({"Acuerdos":self.plan("Acuerdo ficticio")})
        with self.assertRaises(ValueError):validate_application(self.values,self.values|{"Acuerdos":"Otro texto"},g)
    def test_no_plan_or_empty_notes(self):
        with self.assertRaises(ValueError):self.generate({})
        with self.assertRaises(ValueError):self.generate({"Acuerdos":self.plan()})
    def test_wrong_source_for_field(self):
        with self.assertRaises(ValueError):self.generate({"Acuerdos":self.plan(tokens=[f"act:{self.i}:objetivo"])})
    def test_existing_and_prepared_status(self):
        v=self.values|{"Seguimiento":"Texto"}
        s=status(v,set(v),self.report,{"Acuerdos":self.plan("Texto")})
        self.assertEqual(s["Seguimiento"],"Con contenido")
        self.assertEqual(s["Acuerdos"],"Preparado")
        self.assertEqual(s["Motivo y objetivo"],"Pendiente")
if __name__=="__main__":unittest.main()

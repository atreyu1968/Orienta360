import unittest
from academic_demo import open_demo
from academic_admin import transfer
from informes import fields,new_report,get,update,preview_text,render
from referente_ix_guardado import pack,validate_stored,VARIANTS
from orientacion_aux import REF,REFP
from referente_ix_matriz import SOURCE_SHA,COMP
from copy import deepcopy

def pick(table,col,level):
    return {"tabla":table,"columna":col,"nivel":level}

class StoredMatrixTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
        transfer(self.db,1,2,1,"2026-10-11")
    def create(self,code=REF):
        vals={k:"" for k in fields(code)}
        rid=new_report(self.db,1,1,"2026-11-12",code,vals)
        vals={k:"Texto ficticio" for k in vals}
        vals["Director/a (ficticio)"]="FICTICIO DIRECCION"
        for k in COMP:vals["Último nivel adecuado "+k]="Sin valorar"
        if code==REFP:vals["Año PDC confirmado"]="1.º PDC"
        return rid,vals
    def test_roundtrip(self):
        rid,v=self.create()
        v["Último nivel adecuado STEM"]="2.º ESO"
        update(self.db,1,rid,1,v,matrix=[pick("IX.C-ESO",6,"1.º ESO")])
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["matriz_ix"]["materias"],[pick("IX.C-ESO",6,"1.º ESO")])
        self.assertEqual(p["matriz_ix"]["competencias"],[pick("IX.C-COMP",2,"2.º ESO")])
        self.assertEqual(p["matriz_ix"]["sha256_original"],SOURCE_SHA)
        self.assertIn("Matemáticas: 1.º ESO",preview_text(get(self.db,1,rid)))
    def test_update_comp_without_resending_subjects(self):
        rid,v=self.create()
        update(self.db,1,rid,1,v,matrix=[pick("IX.C-ESO",6,"1.º ESO")])
        v["Último nivel adecuado STEM"]="3.º ESO"
        update(self.db,1,rid,2,v)
        p=get(self.db,1,rid)["contenido"]
        self.assertEqual(p["matriz_ix"]["competencias"],[pick("IX.C-COMP",2,"3.º ESO")])
        self.assertEqual(len(p["matriz_ix"]["materias"]),1)
        self.assertEqual(len(p["historial_matriz_ix"]),2)
    def test_review_immutable(self):
        rid,v=self.create()
        update(self.db,1,rid,1,v,True,matrix=[pick("IX.C-ESO",6,"1.º ESO")])
        with self.assertRaises(ValueError):update(self.db,1,rid,2,v,matrix=[])
        self.assertTrue(render(get(self.db,1,rid),"pdf").startswith(b"%PDF"))
    def test_wrong_owner_and_revision(self):
        rid,v=self.create()
        for aid,rev in ((999,1),(1,99)):
            with self.assertRaises(ValueError):update(self.db,aid,rid,rev,v,matrix=[])
    def test_cross_variant_rollback(self):
        rid,v=self.create()
        with self.assertRaises(ValueError):update(self.db,1,rid,1,v,matrix=[pick("IX.D-MAT",0,"1.º PDC")])
        self.assertEqual(get(self.db,1,rid)["revision"],1)
        self.assertNotIn("matriz_ix",get(self.db,1,rid)["contenido"])
    def test_pdc_explicit(self):
        rid,v=self.create(REFP)
        v["Último nivel adecuado CCL"]="1.º PDC"
        update(self.db,1,rid,1,v,matrix=[pick("IX.D-MAT",0,"1.º PDC")])
        self.assertEqual(get(self.db,1,rid)["contenido"]["matriz_ix"]["variante"],"IX.D")
    def test_reject_duplicate_comp_source(self):
        _,v=self.create()
        with self.assertRaises(ValueError):pack(REF,v,[pick("IX.C-COMP",0,"1.º ESO")])
    def test_tampering(self):
        _,v=self.create()
        data=pack(REF,v,[])
        for key,value in (("sha256_original","0"*64),("version",2),("competencias",[pick("IX.C-COMP",0,"1.º ESO")])):
            modified=deepcopy(data);modified[key]=value
            with self.assertRaises(ValueError):validate_stored(REF,v,modified)
    def test_clear_and_legacy(self):
        rid,v=self.create()
        update(self.db,1,rid,1,v)
        self.assertNotIn("matriz_ix",get(self.db,1,rid)["contenido"])
        update(self.db,1,rid,2,v,matrix=[pick("IX.C-ESO",6,"1.º ESO")])
        update(self.db,1,rid,3,v,matrix=[])
        self.assertEqual(get(self.db,1,rid)["contenido"]["matriz_ix"]["materias"],[])
    def test_non_ix(self):
        code="ORI-04"
        v={k:"" for k in fields(code)}
        rid=new_report(self.db,1,1,"2026-11-12",code,v)
        with self.assertRaises(ValueError):update(self.db,1,rid,1,v,matrix=[])
if __name__=="__main__":unittest.main()

import unittest
import sqlite3
from academic_demo import open_demo
from autenticacion import bootstrap,authenticate,add_user,logout
from permisos import install,prepare,install_triggers,restricted,record,audit_rows,revoke_desktop
from configuracion import save_centre,centre
from expediente import new_action
from informes import fields,new_report,update

PASSWORD="Frase ficticia de prueba 2026"
OTHER="Otra frase ficticia 2027"

class PermissionsTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE audit_demo(id INTEGER PRIMARY KEY,evento TEXT,tabla TEXT,registro_id INTEGER)")
        install(self.db)
        prepare(self.db)
        install_triggers(self.db)
        self.db.commit()
        self.admin_id=bootstrap(self.db,"demo.admin",PASSWORD)
        admin=authenticate(self.db,"demo.admin",PASSWORD)
        self.orient_id=add_user(self.db,admin,"demo.orientador",OTHER,"orientador")
        logout(self.db,admin)
    def admin(self):
        return authenticate(self.db,"demo.admin",PASSWORD)
    def orient(self):
        return authenticate(self.db,"demo.orientador",OTHER)
    def test_admin_cannot_read_or_write_students(self):
        with restricted(self.db,self.admin()):
            for sql in ("SELECT * FROM alumnado","SELECT * FROM informes_demo","DELETE FROM alumnado"):
                with self.assertRaises(sqlite3.DatabaseError):
                    self.db.execute(sql).fetchall()
    def test_admin_configuration(self):
        with restricted(self.db,self.admin()):
            save_centre(self.db,"IES FICTICIO","DEMO-003","","EOEP FICTICIO","FICTICIO PROFESIONAL")
            self.assertEqual(centre(self.db)[1],"DEMO-003")
            self.assertTrue(any(r[1]==self.admin_id and r[3]=="centro_demo" for r in audit_rows(self.db)))
    def test_orientator_no_auth_or_configuration_write(self):
        with restricted(self.db,self.orient()):
            for sql in ("SELECT * FROM usuarios_demo","UPDATE centro_demo SET codigo='DEMO-003'","SELECT * FROM accesos_demo"):
                with self.assertRaises(sqlite3.DatabaseError):
                    self.db.execute(sql).fetchall()
            self.assertEqual(centre(self.db)[1],"DEMO-001")
    def test_write_actor(self):
        with restricted(self.db,self.orient()):
            iid=new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio")
        with restricted(self.db,self.admin()):
            self.assertTrue(any(r[1]==self.orient_id and r[2]=="INSERT" and r[3]=="intervenciones" and r[4]==iid for r in audit_rows(self.db)))
    def test_read_export_metadata(self):
        with restricted(self.db,self.orient()):
            record(self.db,"LECTURA_EXPEDIENTE","alumnado",1)
            rid=new_report(self.db,1,1,"2026-10-12","ORI-14",{k:"" for k in fields("ORI-14")})
            update(self.db,1,rid,1,{k:"Ficticio" for k in fields("ORI-14")},True)
            record(self.db,"EXPORTACION_INTENTO","informes_demo",rid,"odt")
            record(self.db,"EXPORTACION_COMPLETADA","informes_demo",rid,"odt")
        with restricted(self.db,self.admin()):
            rows=audit_rows(self.db)
            self.assertTrue(any(r[2]=="LECTURA_EXPEDIENTE" and r[1]==self.orient_id for r in rows))
            self.assertTrue(any(r[2]=="EXPORTACION_COMPLETADA" and r[5]=="odt" for r in rows))
    def test_denies_ddl_and_attach(self):
        with restricted(self.db,self.orient()):
            for sql in ("DROP TABLE alumnado","ATTACH DATABASE ':memory:' AS externo","PRAGMA foreign_keys=OFF","DELETE FROM accesos_demo"):
                with self.assertRaises(sqlite3.DatabaseError):
                    self.db.execute(sql)
    def test_rollback_audit(self):
        with restricted(self.db,self.orient()):
            with self.assertRaises(ValueError):
                with self.db:
                    self.db.execute("UPDATE alumnado SET nombre='FICTICIO DOS' WHERE id=1")
                    raise ValueError("Prueba de rollback")
        self.assertEqual(self.db.execute("SELECT count(*) FROM accesos_demo WHERE recurso='alumnado'").fetchone()[0],0)
    def test_revocation_denies_previously_executed_sql(self):
        with restricted(self.db,self.orient()):
            sql="SELECT count(*) FROM alumnado"
            self.assertEqual(self.db.execute(sql).fetchone()[0],1)
            revoke_desktop(self.db)
            for statement in (sql,"UPDATE alumnado SET nombre='FICTICIO DOS' WHERE id=1"):
                with self.assertRaises(sqlite3.DatabaseError):self.db.execute(statement).fetchall()
        self.assertEqual(self.db.execute(sql).fetchone()[0],1)
    def test_guard_invalid_session(self):
        s=self.orient()
        logout(self.db,s)
        with self.assertRaises(PermissionError):
            with restricted(self.db,s):
                self.fail("Sesión cerrada aceptada")
    def test_guard_restored_after_exception(self):
        with self.assertRaises(ValueError):
            with restricted(self.db,self.admin()):
                raise ValueError("Prueba")
        self.assertEqual(self.db.execute("SELECT count(*) FROM alumnado").fetchone()[0],1)

if __name__=="__main__":
    unittest.main()

import unittest
import tempfile
from pathlib import Path
from academic_demo import open_demo
from expediente import search,courses_for,timeline,new_action,detail,follow_up
from academic_admin import activate_year,transfer
from secure_demo import create,exclusive,open_checked,copy_checked

class FileTests(unittest.TestCase):
    def setUp(self):
        self.db=open_demo()
        self.addCleanup(self.db.close)
    def add(self):
        return new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio","Resumen ficticio","Acuerdo ficticio","2026-11-12")
    def test_find(self):
        self.assertEqual(search(self.db,"z00z00001z")[0][0],1)
        self.assertEqual(search(self.db,"FICTICIO")[0][0],1)
        self.assertEqual(search(self.db,"FICTICIO",2),[])
    def test_new_action(self):
        iid=self.add()
        row,notes=detail(self.db,1,iid)
        self.assertEqual(row[3],"Objetivo ficticio")
        self.assertEqual(notes,[])
        self.assertEqual(len(timeline(self.db,1,1)),2)
    def test_follow_and_close(self):
        iid=self.add()
        follow_up(self.db,1,iid,"2026-11-12","Nota ficticia",True)
        row,notes=detail(self.db,1,iid)
        self.assertEqual(row[2],"cerrada")
        self.assertEqual(notes,[("2026-11-12","Nota ficticia")])
        with self.assertRaises(ValueError):
            follow_up(self.db,1,iid,"2026-11-13","Otra nota ficticia")
    def test_wrong_owner(self):
        iid=self.add()
        with self.assertRaises(ValueError):
            detail(self.db,99,iid)
        with self.assertRaises(ValueError):
            follow_up(self.db,99,iid,"2026-11-12","Nota")
    def test_closed_year(self):
        iid=self.add()
        activate_year(self.db,2)
        with self.assertRaises(ValueError):
            follow_up(self.db,1,iid,"2026-11-12","Nota")
        self.assertEqual(detail(self.db,1,iid)[0][3],"Objetivo ficticio")
    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            new_action(self.db,1,1,"2026-09-01","Entrevista alumnado","Objetivo")
    def test_rollback(self):
        before=len(timeline(self.db,1))
        with self.assertRaises(ValueError):
            new_action(self.db,1,1,"2026-10-12","Entrevista alumnado","")
        self.assertEqual(len(timeline(self.db,1)),before)
    def test_transfer(self):
        iid=self.add()
        transfer(self.db,1,2,3,"2026-11-02")
        second=new_action(self.db,1,1,"2026-11-03","Seguimiento","Prueba")
        rows=self.db.execute("SELECT matricula_id FROM intervenciones WHERE id IN (?,?) ORDER BY id",(iid,second)).fetchall()
        self.assertNotEqual(rows[0],rows[1])
    def test_review_date(self):
        with self.assertRaises(ValueError):
            new_action(self.db,1,1,"2026-10-12","Seguimiento","Prueba",review="2026-10-11")

class MigrationTests(unittest.TestCase):
    def test_upgrade_v1_and_backup(self):
        secret="Frase de prueba ficticia 2026"
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"demo.db"
            backup=Path(tmp)/"copy.db"
            with exclusive(path):
                create(path,secret)
                db=open_checked(path,secret)
                try:
                    with db:
                        for name, in db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'actor_%'").fetchall():
                            db.execute('DROP TRIGGER "'+name+'"')
                        for table in ("tutoria_eventos_demo","tutoria_demo","coordinacion_demo","entidades_demo","vocacion_eventos_demo","vocacion_demo","asistencia_eventos_demo","asistencia_casos_demo","protocolos_eventos_demo","protocolos_demo","neae_eventos_demo","neae_demo","accesos_demo","auth_eventos_demo","sesiones_demo","usuarios_demo","institucional_demo","agenda_eventos_demo","agenda_demo","medidas_revision_demo","medidas_demo","referentes_demo","competencias_demo","perfil_alumno_demo","centro_demo","informes_demo","solicitud_eventos","solicitudes","representantes","adjuntos"):
                            db.execute("DROP TABLE "+table)
                        db.execute("DROP TABLE seguimientos")
                        db.execute("DROP TABLE actuaciones_detalle")
                        db.execute("UPDATE demo_meta SET version=1")
                finally:
                    db.close()
            copy_checked(path,backup,secret)
            db=open_checked(backup,secret,upgrade=False)
            try:
                self.assertEqual(db.execute("SELECT version FROM demo_meta").fetchone()[0],1)
            finally:
                db.close()
            with exclusive(path):
                db=open_checked(path,secret)
                try:
                    self.assertEqual(db.execute("SELECT version FROM demo_meta").fetchone()[0],15)
                    self.assertEqual(db.execute("SELECT cial FROM alumnado").fetchone()[0],"Z00Z00001Z")
                    iid=new_action(db,1,1,"2026-10-12","Entrevista alumnado","Objetivo ficticio")
                    self.assertEqual(detail(db,1,iid)[0][3],"Objetivo ficticio")
                    self.assertEqual(db.execute("SELECT count(*) FROM audit_demo WHERE tabla='actuaciones_detalle' AND evento='INSERT'").fetchone()[0],1)
                finally:
                    db.close()

if __name__=="__main__":
    unittest.main()

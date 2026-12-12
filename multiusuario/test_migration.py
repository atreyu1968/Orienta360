"""Migración desde el esquema inicial real, únicamente PostgreSQL desechable."""
import os
import unittest
import uuid
from pathlib import Path
import psycopg
from auth import password_digest,login
from operations import read_report,update_report,Conflict,report_history,create_report
from enrollment_academic import create_group,assign_group
from user_admin import set_access

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"),"Sin PostgreSQL desechable")
class MigrationTests(unittest.TestCase):
    def test_preservation_and_rollback(self):
        from psycopg import sql
        from psycopg.conninfo import make_conninfo
        dsn=os.environ["ORIENTA_TEST_DSN"]
        folder=Path(__file__).with_name("migrations")
        migration=(folder/"001_academic.sql").read_text(encoding="utf-8")
        role="orienta_demo_0123456789abcdef"
        password="synthetic_migration_test_only"
        with psycopg.connect(dsn,autocommit=True) as db:
            db.execute((folder/"fixtures"/"000_initial.sql").read_text(encoding="utf-8"))
            uid=db.execute("INSERT INTO orienta.usuarios(login,rol,digest) VALUES ('orientador.demo','orientador',%s) RETURNING id",(password_digest(password),)).fetchone()[0]
            terminal=uuid.uuid4()
            db.execute("INSERT INTO orienta.terminales VALUES (%s,'DEMO',true)",(terminal,))
            sid=db.execute("INSERT INTO orienta.alumnado(cial,nombre,apellidos) VALUES ('Z00Z00001A','FICTICIO','PRUEBA') RETURNING id").fetchone()[0]
            course=db.execute("INSERT INTO orienta.cursos_academicos(inicio,estado) VALUES (2026,'activo') RETURNING id").fetchone()[0]
            report=db.execute("INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo,contenido) VALUES (%s,%s,%s,'DEMO','{}') RETURNING id",(sid,course,uid)).fetchone()[0]
            db.execute("INSERT INTO orienta.acceso_expediente VALUES (%s,%s,true)",(uid,sid))
            token=login(db,"orientador.demo",password,terminal)
            read_report(db,token,terminal,report)
            tables=("usuarios","terminales","sesiones","cursos_academicos","alumnado","acceso_expediente","informes")
            def snapshot():
                return {t:db.execute(sql.SQL("SELECT * FROM orienta.{}").format(sql.Identifier(t))).fetchall() for t in tables}
            before=snapshot()
            audit=db.execute("SELECT id,fecha,usuario_id,terminal_id,accion,informe_id FROM orienta.auditoria ORDER BY id").fetchall()
            # Sin rol técnico: el error se produce después de crear tablas,
            # y debe revertir toda la migración.
            with self.assertRaises(psycopg.Error):
                db.execute(migration)
            db.execute("ROLLBACK")
            self.assertIsNone(db.execute("SELECT to_regclass('orienta.grupos')").fetchone()[0])
            self.assertEqual(snapshot(),before)
            db.execute(sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD {}").format(sql.Identifier(role),sql.Literal(password)))
            db.execute(sql.SQL("GRANT USAGE ON SCHEMA orienta TO {}").format(sql.Identifier(role)))
            db.execute(sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA orienta TO {}").format(sql.Identifier(role)))
            for table,column in (("usuarios","id"),("terminales","id"),("acceso_expediente","usuario_id")):
                db.execute(sql.SQL("GRANT UPDATE ({}) ON orienta.{} TO {}").format(sql.Identifier(column),sql.Identifier(table),sql.Identifier(role)))
            db.execute(sql.SQL("GRANT INSERT, UPDATE ON orienta.sesiones TO {}").format(sql.Identifier(role)))
            db.execute(sql.SQL("GRANT UPDATE ON orienta.informes TO {}").format(sql.Identifier(role)))
            db.execute(sql.SQL("GRANT INSERT ON orienta.auditoria TO {}").format(sql.Identifier(role)))
            db.execute(sql.SQL("GRANT USAGE ON SEQUENCE orienta.auditoria_id_seq TO {}").format(sql.Identifier(role)))
            db.execute(migration)
            self.assertEqual(snapshot(),before)
            self.assertEqual(db.execute("SELECT id,fecha,usuario_id,terminal_id,accion,informe_id FROM orienta.auditoria ORDER BY id").fetchall(),audit)
            group=create_group(db,course,"ESO","1","1A")
            self.assertTrue(assign_group(db,sid,course,group))
            set_access(db,uid,sid,"edicion")
            with self.assertRaises(psycopg.Error):
                db.execute(migration)
            db.execute("ROLLBACK")
            self.assertEqual(db.execute("SELECT count(*) FROM orienta.matriculas").fetchone()[0],1)
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                self.assertEqual(read_report(service,token,terminal,report)[0],report)
                self.assertEqual(update_report(service,token,terminal,report,1,{"demo":"A"}),2)
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("UPDATE orienta.cursos_academicos SET estado='cerrado'")

            # Migrar un informe ya editado: no inventar versiones antiguas ni autor.
            history_migration=(folder/"002_report_history.sql").read_text(encoding="utf-8")
            prior=snapshot()
            db.execute(history_migration)
            self.assertEqual(snapshot(),prior)
            with self.assertRaises(psycopg.Error):
                db.execute(history_migration)
            db.execute("ROLLBACK")
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                history=report_history(service,token,terminal,report)["items"]
                self.assertEqual([(x["revision"],x["origen"],x["editor"]) for x in history],[(2,"migracion",None)])
                self.assertEqual(update_report(service,token,terminal,report,2,{"demo":"B"}),3)
                created=create_report(service,token,terminal,sid,"seguimiento")
                self.assertEqual(report_history(service,token,terminal,created["id"])["items"][0]["origen"],"creacion")
                self.assertEqual(report_history(service,token,terminal,report)["items"][-1]["editor"],"orientador.demo")
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("DELETE FROM orienta.informe_versiones")
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("UPDATE orienta.informe_versiones SET contenido='{}'")

            closure=(folder/"003_report_closure.sql").read_text(encoding="utf-8")
            prior=snapshot()
            db.execute(closure)
            self.assertEqual(snapshot(),prior)
            prior=snapshot()
            db.execute((folder/"004_structured_closure.sql").read_text(encoding="utf-8"))
            self.assertEqual(snapshot(),prior)
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                from operations import finalize_report
                self.assertEqual(finalize_report(service,token,terminal,report,3)["estado"],"revisado")
                with self.assertRaises(psycopg.errors.CheckViolation):
                    service.execute("UPDATE orienta.informes SET estado='borrador',revision=revision+1 WHERE id=%s",(report,))

                from structured_reports import TITLES, empty_payload, VALUES, INTERNAL_TEMPLATES,field_values
                from psycopg.types.json import Jsonb
                for code in INTERNAL_TEMPLATES:
                    title=TITLES[code]
                    payload=empty_payload(code)
                    self.assertFalse(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0])
                    payload["campos"]={k:VALUES[1] for k in payload["campos"]}
                    self.assertTrue(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0])
                    payload["campos"]["Intruso"]=VALUES[1]
                    self.assertFalse(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0])

            prior=snapshot()
            db.execute((folder/"005_report_context.sql").read_text(encoding="utf-8"))
            self.assertEqual(snapshot(),prior)
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                self.assertIsNone(read_report(service,token,terminal,report,include_context=True)[5])
                new=create_report(service,token,terminal,sid,"ORI-04")
                context=read_report(service,token,terminal,new["id"],include_context=True)[5]
                self.assertEqual(context["cial"],"Z00Z00001A")
                self.assertEqual(context["grupo"],"1A")
                self.assertEqual(context["autor"],"orientador.demo")
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("UPDATE orienta.informe_contexto SET datos='{}'")
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("DELETE FROM orienta.informe_contexto")

            from institution_admin import get_centre,save_centre,get_profile,save_profile,CARGOS
            prior=snapshot()
            db.execute((folder/"006_institution.sql").read_text(encoding="utf-8"))
            self.assertEqual(snapshot(),prior)
            self.assertIsNone(get_centre(db))
            self.assertEqual(save_centre(db,"FICTICIO IES A","DEMO-0001","FICTICIO Municipio","",0),1)
            self.assertEqual(save_profile(db,uid,"FICTICIO Profesional A",CARGOS[0],0),1)
            with self.assertRaises(ValueError):
                save_centre(db,"FICTICIO IES B","DEMO-0002","FICTICIO Municipio","",0)
            with self.assertRaises(ValueError):
                save_profile(db,uid,"FICTICIO Profesional B",CARGOS[1],0)
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                first=create_report(service,token,terminal,sid,"ORI-14")
                context=read_report(service,token,terminal,first["id"],include_context=True)[5]
                self.assertEqual(context["centro_codigo"],"DEMO-0001")
                self.assertEqual(context["profesional_nombre"],"FICTICIO Profesional A")
                self.assertEqual(context["profesional_cargo"],CARGOS[0])
                self.assertEqual(context["centro_revision"],1)
                self.assertEqual(context["profesional_revision"],1)
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("SELECT * FROM orienta.perfil_profesional")
                save_centre(db,"FICTICIO IES B","DEMO-0002","FICTICIO Municipio","",1)
                save_profile(db,uid,"FICTICIO Profesional B",CARGOS[1],1)
                self.assertEqual(read_report(service,token,terminal,first["id"],include_context=True)[5],context)
                second=create_report(service,token,terminal,sid,"ORI-14")
                updated=read_report(service,token,terminal,second["id"],include_context=True)[5]
                self.assertEqual(updated["centro_codigo"],"DEMO-0002")
                self.assertEqual(updated["profesional_cargo"],CARGOS[1])
                self.assertEqual(updated["centro_revision"],2)
                self.assertEqual(db.execute("SELECT rol FROM orienta.usuarios WHERE id=%s",(uid,)).fetchone()[0],"orientador")

            prior=snapshot()
            db.execute((folder/"007_psychology.sql").read_text(encoding="utf-8"))
            self.assertEqual(snapshot(),prior)
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                from structured_reports import PSYCHOLOGY_TYPES
                for code in (*INTERNAL_TEMPLATES,*PSYCHOLOGY_TYPES):
                    title=TITLES[code]
                    payload=empty_payload(code)
                    self.assertFalse(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0])
                    payload["campos"]={k:field_values(code,k)[1] for k in payload["campos"]}
                    self.assertTrue(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0],code)
                first=create_report(service,token,terminal,sid,"AUX-PSI-PROP")
                payload=empty_payload("AUX-PSI-PROP")
                payload["campos"]={k:field_values("AUX-PSI-PROP",k)[1] for k in payload["campos"]}
                update_report(service,token,terminal,first["id"],1,payload)
                finalize_report(service,token,terminal,first["id"],2)
                with self.assertRaises(Conflict):
                    create_report(service,token,terminal,sid,"AUX-PSI-ACT")
                linked=create_report(service,token,terminal,sid,"AUX-PSI-ACT",first["id"])
                source=read_report(service,token,terminal,linked["id"],include_context=True)[5]["informe_previo"]
                self.assertEqual((source["id"],source["revision"],source["inicial_id"]),(first["id"],3,first["id"]))

            prior=snapshot()
            db.execute((folder/"008_auxiliary_reports.sql").read_text(encoding="utf-8"))
            self.assertEqual(snapshot(),prior)
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                for code,title in TITLES.items():
                    payload=empty_payload(code)
                    self.assertFalse(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0],code)
                    payload["campos"]={k:field_values(code,k)[1] for k in payload["campos"]}
                    self.assertTrue(service.execute("SELECT orienta.contenido_completo(%s,%s)",(title,Jsonb(payload))).fetchone()[0],code)
                with self.assertRaises(Conflict):
                    create_report(service,token,terminal,sid,"AUX-CO-2")
                consent=create_report(service,token,terminal,sid,"AUX-EOEP-VIII")
                payload=empty_payload("AUX-EOEP-VIII")
                payload["campos"]={k:field_values("AUX-EOEP-VIII",k)[1] for k in payload["campos"]}
                payload["campos"]["Responsable legal 2 (ficticio)"]=""
                self.assertFalse(service.execute("SELECT orienta.contenido_completo(%s,%s)",(TITLES["AUX-EOEP-VIII"],Jsonb(payload))).fetchone()[0])
                payload["campos"]["DNI de prueba 2"]=""
                update_report(service,token,terminal,consent["id"],1,payload)
                self.assertEqual(finalize_report(service,token,terminal,consent["id"],2)["estado"],"revisado")

            from branding import normalize,historical_logos
            from branding_admin import get_branding,save_branding
            from PIL import Image
            from io import BytesIO
            prior=snapshot()
            db.execute((folder/"009_branding.sql").read_text(encoding="utf-8"))
            self.assertEqual(snapshot(),prior)
            img=BytesIO()
            Image.new("RGB",(300,100),"#24496c").save(img,format="PNG")
            logo=normalize(img.getvalue())
            config=get_branding(db)
            self.assertIsNone(config["gobierno"])
            revision=save_branding(db,{"gobierno":logo,"centro":logo},config["revision"])
            with self.assertRaises(ValueError):
                save_branding(db,{"gobierno":None,"centro":None},config["revision"])
            with psycopg.connect(make_conninfo(dsn,user=role,password=password),autocommit=True) as service:
                new=create_report(service,token,terminal,sid,"ORI-14")
                ctx=read_report(service,token,terminal,new["id"],include_context=True)[5]
                self.assertEqual(historical_logos(ctx),{"gobierno":logo,"centro":logo})
                self.assertEqual(ctx["centro_revision"],revision)
                self.assertEqual(historical_logos(read_report(service,token,terminal,consent["id"],include_context=True)[5]),{})
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    service.execute("UPDATE orienta.centro_config SET logo_gobierno=NULL")
                save_branding(db,{"gobierno":None,"centro":None},revision)
                self.assertEqual(read_report(service,token,terminal,new["id"],include_context=True)[5],ctx)
                later=create_report(service,token,terminal,sid,"ORI-14")
                self.assertEqual(historical_logos(read_report(service,token,terminal,later["id"],include_context=True)[5]),{})

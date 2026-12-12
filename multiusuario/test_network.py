"""Prueba integral de red con PostgreSQL desechable y PKI temporal.
Ejecutar únicamente en CI, con una base vacía y ORIENTA_TEST_DSN.
"""
import os
import ssl
import uuid
import tempfile
import threading
import subprocess
import unittest
from pathlib import Path
import psycopg
from auth import password_digest
from client import Client, RevisionConflict
from server import Server, Handler
from structured_reports import empty_payload, TITLES, VALUES,field_values

@unittest.skipUnless(os.environ.get("ORIENTA_TEST_DSN"), "Sin PostgreSQL de prueba")
class NetworkTests(unittest.TestCase):
    def test_two_terminals(self):
        dsn=os.environ["ORIENTA_TEST_DSN"]
        with tempfile.TemporaryDirectory() as tmp, psycopg.connect(dsn,autocommit=True) as db:
            root=Path(tmp)
            def openssl(*args):
                subprocess.run(["openssl",*args],cwd=root,check=True,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            openssl("req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                    "-subj","/CN=Orienta360 Test CA","-keyout","ca.key","-out","ca.pem",
                    "-addext","basicConstraints=critical,CA:TRUE",
                    "-addext","keyUsage=critical,keyCertSign,cRLSign")
            def issue(name,cn,extensions):
                openssl("req","-newkey","rsa:2048","-nodes","-subj","/CN="+cn,
                        "-keyout",name+".key","-out",name+".csr")
                (root/(name+".ext")).write_text(extensions,encoding="ascii")
                openssl("x509","-req","-in",name+".csr","-CA","ca.pem","-CAkey","ca.key",
                        "-CAcreateserial","-days","1","-extfile",name+".ext","-out",name+".pem")
            issue("server","localhost","basicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost\n")
            terminals=[uuid.uuid4() for _ in range(3)]
            for i,t in enumerate(terminals):
                issue(f"client{i}",str(t),"basicConstraints=CA:FALSE\nextendedKeyUsage=clientAuth\n")
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
            password="Synthetic-test-only-2026"
            ids=[]
            for i,t in enumerate(terminals):
                ids.append(db.execute("INSERT INTO orienta.usuarios(login,rol,digest) VALUES (%s,'orientador',%s) RETURNING id",(f"demo{i}",password_digest(password))).fetchone()[0])
                db.execute("INSERT INTO orienta.terminales VALUES (%s,%s,%s)",(t,f"DEMO-{i}",i<2))
            student=db.execute("INSERT INTO orienta.alumnado(nombre,apellidos) VALUES ('FICTICIO','PRUEBA') RETURNING id").fetchone()[0]
            other=db.execute("INSERT INTO orienta.alumnado(nombre,apellidos) VALUES ('FICTICIO 2','PRUEBA') RETURNING id").fetchone()[0]
            db.execute("INSERT INTO orienta.acceso_expediente VALUES (%s,%s,false)",(ids[0],other))
            year=db.execute("INSERT INTO orienta.cursos_academicos(inicio,estado) VALUES (2026,'activo') RETURNING id").fetchone()[0]
            group=db.execute("INSERT INTO orienta.grupos(curso_id,ensenanza,nivel,codigo) VALUES (%s,'ESO','1','A') RETURNING id",(year,)).fetchone()[0]
            db.execute("INSERT INTO orienta.matriculas(alumno_id,curso_id,grupo_id) VALUES (%s,%s,%s)",(student,year,group))
            report=db.execute("INSERT INTO orienta.informes(alumno_id,curso_id,autor_id,titulo) VALUES (%s,%s,%s,'DEMO') RETURNING id",(student,year,ids[0])).fetchone()[0]
            for uid in ids[:2]:
                db.execute("INSERT INTO orienta.acceso_expediente VALUES (%s,%s,true)",(uid,student))
            context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.minimum_version=ssl.TLSVersion.TLSv1_2
            context.load_cert_chain(root/"server.pem",root/"server.key")
            context.load_verify_locations(cafile=str(root/"ca.pem"))
            context.verify_mode=ssl.CERT_REQUIRED
            server=Server(("127.0.0.1",0),Handler)
            server.dsn=dsn
            server.socket=context.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                url=f"https://localhost:{server.server_address[1]}"
                clients=[Client(url,str(root/"ca.pem"),str(root/f"client{i}.pem"),str(root/f"client{i}.key")) for i in range(3)]
                a,b,c=clients
                with self.assertRaises(PermissionError):
                    c.login("demo2",password)
                with self.assertRaises(PermissionError):
                    a.login("demo0","wrong")
                a.login("demo0",password)
                b.login("demo1",password)
                self.assertEqual({x["id"] for x in a.list_expedients()["items"]},{student,other})
                self.assertEqual([x["id"] for x in b.list_expedients()["items"]],[student])
                self.assertEqual(a.list_expedients(student)["items"][0]["id"],other)
                self.assertEqual(b.list_reports(student)["items"][0]["id"],report)
                self.assertTrue(b.list_reports(student)["items"][0]["editar"])
                self.assertEqual(a.list_reports(other)["items"],[])
                with self.assertRaises(PermissionError):
                    a.create_report(other,"seguimiento")
                with self.assertRaises(PermissionError):
                    b.create_report(other,"seguimiento")
                created=a.create_report(student,"seguimiento")
                self.assertEqual(created["revision"],1)
                self.assertEqual(b.read_report(created["id"])["titulo"],"DEMO · Seguimiento")
                self.assertEqual(b.save_report(created["id"],1,{"demo":"C"})["revision"],2)
                with self.assertRaises(RevisionConflict):
                    a.save_report(created["id"],1,{"demo":"B"})
                with self.assertRaises(PermissionError):
                    b.list_reports(other)
                db.execute("DELETE FROM orienta.acceso_expediente WHERE usuario_id=%s AND alumno_id=%s",(ids[0],other))
                with self.assertRaises(PermissionError):
                    a.list_reports(other)
                self.assertEqual(a.read_report(report)["revision"],1)
                self.assertEqual(b.read_report(report)["revision"],1)
                self.assertEqual(a.save_report(report,1,{"demo":"A"})["revision"],2)
                with self.assertRaises(RevisionConflict):
                    b.save_report(report,1,{"demo":"B"})
                self.assertEqual(b.read_report(report)["contenido"],{"demo":"A"})
                self.assertEqual([x["revision"] for x in b.report_history(created["id"])["items"]],[1,2])
                with self.assertRaises(RevisionConflict):
                    a.restore_revision(created["id"],1,3)
                restored=a.restore_revision(created["id"],1,2)
                self.assertEqual(restored,{"revision":3,"origen":1})
                versions=b.report_history(created["id"])["items"]
                self.assertEqual([x["contenido"] for x in versions],[{},{"demo":"C"},{}])
                self.assertEqual(versions[-1]["editor"],"demo0")
                db.execute("UPDATE orienta.acceso_expediente SET editar=false WHERE alumno_id=%s AND usuario_id=%s",(student,ids[1]))
                with self.assertRaises(PermissionError):
                    b.restore_revision(created["id"],2,3)
                db.execute("UPDATE orienta.acceso_expediente SET editar=true WHERE alumno_id=%s AND usuario_id=%s",(student,ids[1]))
                with self.assertRaises(PermissionError):
                    b.finalize_report(created["id"],3)
                with self.assertRaises(RevisionConflict):
                    a.finalize_report(created["id"],3)
                self.assertEqual(a.save_report(created["id"],3,{"demo":"B"})["revision"],4)
                with self.assertRaises(RevisionConflict):
                    a.finalize_report(created["id"],3)
                self.assertEqual(a.finalize_report(created["id"],4),{"revision":5,"estado":"revisado"})
                for actor in (a,b):
                    with self.assertRaises(RevisionConflict):
                        actor.save_report(created["id"],5,{"demo":"C"})
                    with self.assertRaises(RevisionConflict):
                        actor.restore_revision(created["id"],2,5)
                self.assertEqual(b.read_report(created["id"])["estado"],"revisado")
                self.assertEqual(b.report_history(created["id"])["items"][-1]["revision"],5)
                self.assertEqual(b.report_history(created["id"])["items"][-1]["estado"],"revisado")
                with self.assertRaises(psycopg.errors.CheckViolation):
                    db.execute("UPDATE orienta.informes SET estado='borrador',revision=revision+1 WHERE id=%s",(created["id"],))
                structured=a.create_report(student,"ORI-14")
                sid=structured["id"]
                self.assertEqual(a.read_report(sid)["titulo"],TITLES["ORI-14"])
                snapshot=a.read_report(sid)["contexto"]
                self.assertEqual(snapshot["grupo"],"A")
                self.assertEqual(snapshot["autor"],"demo0")
                self.assertEqual(snapshot["curso_inicio"],2026)
                self.assertEqual(snapshot["origen"],"creacion")
                self.assertIsNone(snapshot["centro"])
                group2=db.execute("INSERT INTO orienta.grupos(curso_id,ensenanza,nivel,codigo) VALUES (%s,'ESO','1','B') RETURNING id",(year,)).fetchone()[0]
                db.execute("UPDATE orienta.matriculas SET grupo_id=%s WHERE alumno_id=%s AND curso_id=%s",(group2,student,year))
                self.assertEqual(b.read_report(sid)["contexto"],snapshot)
                newer=a.create_report(student,"ORI-05")
                self.assertEqual(a.read_report(newer["id"])["contexto"]["grupo"],"B")
                payload=empty_payload("ORI-14")
                key=next(iter(payload["campos"]))
                payload["campos"][key]=VALUES[1]
                self.assertEqual(a.save_report(sid,1,payload)["revision"],2)
                self.assertEqual(b.read_report(sid)["contenido"],payload)
                with self.assertRaises(RuntimeError):
                    b.save_report(sid,2,empty_payload("ORI-05"))
                bad=empty_payload("ORI-14")
                bad["campos"][key]="Valor no autorizado"
                with self.assertRaises(RuntimeError):
                    b.save_report(sid,2,bad)
                self.assertEqual(b.read_report(sid)["revision"],2)
                self.assertEqual(a.restore_revision(sid,1,2),{"revision":3,"origen":1})
                self.assertEqual(a.read_report(sid)["contenido"],{})
                with self.assertRaises(RevisionConflict):
                    a.finalize_report(sid,3)
                self.assertEqual(a.save_report(sid,3,payload)["revision"],4)
                with self.assertRaises(RevisionConflict):
                    a.finalize_report(sid,4)
                with self.assertRaises(psycopg.errors.CheckViolation):
                    db.execute("UPDATE orienta.informes SET estado='revisado',revision=revision+1 WHERE id=%s",(sid,))
                full=empty_payload("ORI-14")
                full["campos"]={k:VALUES[1] for k in full["campos"]}
                self.assertEqual(a.save_report(sid,4,full)["revision"],5)
                with self.assertRaises(PermissionError):
                    b.finalize_report(sid,5)
                with self.assertRaises(RevisionConflict):
                    a.finalize_report(sid,4)
                self.assertEqual(a.finalize_report(sid,5),{"revision":6,"estado":"revisado"})
                self.assertEqual(b.read_report(sid)["contenido"],full)
                self.assertEqual(b.read_report(sid)["contexto"],snapshot)
                self.assertEqual(b.report_history(sid)["items"][-1]["estado"],"revisado")
                with self.assertRaises(RevisionConflict):
                    b.save_report(sid,6,payload)
                with self.assertRaises(RevisionConflict):
                    a.restore_revision(sid,2,6)
                psi=a.create_report(student,"AUX-PSI-PROP")
                with self.assertRaises(RevisionConflict):
                    a.create_report(student,"AUX-PSI-ACT",psi["id"])
                form=empty_payload("AUX-PSI-PROP")
                form["campos"]={k:field_values("AUX-PSI-PROP",k)[1] for k in form["campos"]}
                a.save_report(psi["id"],1,form)
                a.finalize_report(psi["id"],2)
                with self.assertRaises(RevisionConflict):
                    a.create_report(student,"AUX-PSI-FAMILIA",sid)
                update=b.create_report(student,"AUX-PSI-ACT",psi["id"])
                source=b.read_report(update["id"])["contexto"]["informe_previo"]
                self.assertEqual((source["id"],source["revision"]),(psi["id"],3))
                act=a.create_report(student,"AUX-PSI-FAMILIA",psi["id"])
                form=empty_payload("AUX-PSI-FAMILIA")
                form["campos"]={k:field_values("AUX-PSI-FAMILIA",k)[1] for k in form["campos"]}
                a.save_report(act["id"],1,form)
                self.assertEqual(a.finalize_report(act["id"],2)["estado"],"revisado")
                with self.assertRaises(RevisionConflict):
                    a.create_report(student,"AUX-CO-2")
                second_level=db.execute("INSERT INTO orienta.grupos(curso_id,ensenanza,nivel,codigo) VALUES (%s,'ESO','2','C') RETURNING id",(year,)).fetchone()[0]
                db.execute("UPDATE orienta.matriculas SET grupo_id=%s WHERE alumno_id=%s AND curso_id=%s",(second_level,student,year))
                for code in ("AUX-EOEP-VIII","AUX-DIV-3A","AUX-DIV-3B","AUX-DIV-3C","AUX-CO-2","AUX-CO-FIN","AUX-REF-ESO","AUX-REF-PDC"):
                    doc=a.create_report(student,code)
                    form=empty_payload(code)
                    form["campos"]={k:field_values(code,k)[1] for k in form["campos"]}
                    a.save_report(doc["id"],1,form)
                    self.assertEqual(a.finalize_report(doc["id"],2)["estado"],"revisado",code)
                with self.assertRaises(RevisionConflict):
                    a.create_report(student,"AUX-CO-3")
                third_level=db.execute("INSERT INTO orienta.grupos(curso_id,ensenanza,nivel,codigo) VALUES (%s,'ESO','3','D') RETURNING id",(year,)).fetchone()[0]
                db.execute("UPDATE orienta.matriculas SET grupo_id=%s WHERE alumno_id=%s AND curso_id=%s",(third_level,student,year))
                doc=a.create_report(student,"AUX-CO-3")
                form=empty_payload("AUX-CO-3")
                form["campos"]={k:field_values("AUX-CO-3",k)[1] for k in form["campos"]}
                a.save_report(doc["id"],1,form)
                self.assertEqual(a.finalize_report(doc["id"],2)["estado"],"revisado")
                self.assertEqual(a.authorize_export(doc["id"],3,"pdf")["estado"],"revisado")
                self.assertEqual(b.authorize_export(doc["id"],3,"odt")["revision"],3)
                with self.assertRaises(RevisionConflict):
                    a.authorize_export(doc["id"],2,"docx")
                with self.assertRaises(RevisionConflict):
                    a.authorize_export(update["id"],1,"pdf")
                with self.assertRaises(PermissionError):
                    a.authorize_export(9999999,3,"pdf")
                self.assertEqual(db.execute("SELECT count(*) FROM orienta.auditoria WHERE informe_id=%s AND accion LIKE 'AUTORIZACION_EXPORTACION_%%'",(doc["id"],)).fetchone()[0],2)
                self.assertEqual(a.authorize_print(doc["id"],3)["revision"],3)
                with self.assertRaises(RevisionConflict):
                    a.authorize_print(doc["id"],2)
                with self.assertRaises(RevisionConflict):
                    a.authorize_print(update["id"],1)
                with self.assertRaises(PermissionError):
                    a.authorize_print(9999999,3)
                self.assertEqual(db.execute("SELECT count(*) FROM orienta.auditoria WHERE informe_id=%s AND accion='AUTORIZACION_IMPRESION_REV_3'",(doc["id"],)).fetchone()[0],1)
                old=b.token
                b.token=a.token
                with self.assertRaises(PermissionError):
                    b.read_report(report)
                b.token=old
                a.logout()
                self.assertEqual(b.read_report(report)["revision"],2)
                db.execute("UPDATE orienta.terminales SET autorizado=false WHERE id=%s",(terminals[1],))
                with self.assertRaises(PermissionError):
                    b.read_report(report)
                with self.assertRaises(PermissionError):
                    b.list_expedients()
            finally:
                server.shutdown()
                server.server_close()
                worker.join(timeout=10)

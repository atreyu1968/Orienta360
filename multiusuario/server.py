"""Servidor HTTPS experimental, exclusivamente datos sintéticos.
Requiere CA privada dedicada y certificados cliente con CN UUID único.
No publicar en Internet. No apto para producción.
"""
import json
import os
import ssl
import uuid
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import psycopg
from auth import login
from operations import read_report, update_report, end_session, Conflict, list_expedients, list_reports, create_report, report_history, restore_revision, finalize_report, authorize_export, authorize_print

MAX_BODY=65536
MAX_WORKERS=16
class Server(ThreadingHTTPServer):
    daemon_threads=True
    slots=threading.BoundedSemaphore(MAX_WORKERS)
    def verify_request(self,request,address):
        policy=getattr(self,"network_policy",None)
        return (policy is None or policy.allows(address[0])) and super().verify_request(request,address)

    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(10)
        super().setup()
    def log_message(self,*args):
        pass
    def response(self,status,data):
        body=json.dumps(data,ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def terminal(self):
        cert=self.connection.getpeercert()
        names=[v for part in cert.get("subject",()) for k,v in part if k=="commonName"]
        if len(names)!=1:
            raise PermissionError()
        return uuid.UUID(names[0])
    def do_POST(self):
        try:
            terminal=self.terminal()
            if self.headers.get("Transfer-Encoding"):
                raise ValueError()
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=MAX_BODY:
                raise ValueError()
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError()
            with psycopg.connect(self.server.dsn,autocommit=True,connect_timeout=5,
                                 options="-c statement_timeout=5000 -c lock_timeout=3000") as conn:
                if self.path=="/v1/login":
                    username=data["usuario"]
                    if not isinstance(username,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,39}",username):
                        raise PermissionError()
                    token=login(conn,username,data["password"],terminal)
                    result={"token":token}
                else:
                    header=self.headers.get("Authorization","")
                    if not re.fullmatch(r"Bearer [A-Za-z0-9_-]{43}",header):
                        raise PermissionError()
                    token=header[7:]
                    if self.path=="/v1/expedientes":
                        result=list_expedients(conn,token,terminal,data.get("after",0))
                    elif self.path=="/v1/expediente/informes":
                        result=list_reports(conn,token,terminal,data["id"],data.get("after",0))
                    elif self.path=="/v1/informe/historial":
                        result=report_history(conn,token,terminal,data["id"],data.get("after",0))
                    elif self.path=="/v1/informe/validar":
                        result=finalize_report(conn,token,terminal,data["id"],data["revision"])
                    elif self.path=="/v1/informe/recuperar":
                        result=restore_revision(conn,token,terminal,data["id"],data["origen"],data["revision"])
                    elif self.path=="/v1/informe/imprimir":
                        result=authorize_print(conn,token,terminal,data["id"],data["revision"])
                    elif self.path=="/v1/informe/exportar":
                        result=authorize_export(conn,token,terminal,data["id"],data["revision"],data["formato"])
                    elif self.path=="/v1/informe/crear":
                        result=create_report(conn,token,terminal,data["id"],data["tipo"],data.get("previo"))
                    elif self.path=="/v1/informe/leer":
                        row=read_report(conn,token,terminal,int(data["id"]),include_context=True)
                        result=dict(zip(("id","titulo","contenido","revision","estado","contexto"),row))
                    elif self.path=="/v1/informe/guardar":
                        content=data["contenido"]
                        # Validación del contenido según el modelo persistido, en operations.
                        if not isinstance(content,dict) or not content:
                            raise ValueError()
                        result={"revision":update_report(conn,token,terminal,int(data["id"]),int(data["revision"]),content)}
                    elif self.path=="/v1/logout":
                        end_session(conn,token,terminal)
                        result={"ok":True}
                    else:
                        self.response(404,{"error":"Ruta inexistente"})
                        return
            self.response(200,result)
        except PermissionError:
            self.response(403,{"error":"Acceso denegado"})
        except Conflict:
            self.response(409,{"error":"Conflicto de revisión"})
        except (ValueError,TypeError,KeyError,UnicodeError):
            self.response(400,{"error":"Solicitud no válida"})
        except Exception:
            self.response(503,{"error":"Servicio no disponible"})

def main():
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(os.environ["ORIENTA_CERT"],os.environ["ORIENTA_KEY"])
    context.load_verify_locations(cafile=os.environ["ORIENTA_CLIENT_CA"])
    context.verify_mode=ssl.CERT_REQUIRED
    # Solo loopback por defecto; abrir LAN requiere configuración expresa.
    host=os.environ.get("ORIENTA_BIND","127.0.0.1")
    server=Server((host,8443),Handler)
    server.dsn=os.environ["ORIENTA_DSN"]
    server.socket=context.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
    try:
        server.serve_forever()
    finally:
        server.server_close()

if __name__=="__main__":
    main()

"""Cliente HTTPS DEMO: verifica servidor y presenta certificado de terminal."""
import json
import ssl
import urllib.request
import urllib.error
from urllib.parse import urlsplit

class RevisionConflict(Exception): pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class Client:
    def __init__(self,url,ca,cert,key):
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.path not in ("","/") or parsed.query or parsed.fragment:
            raise ValueError("Dirección HTTPS de servidor requerida")
        self.url=url.rstrip("/")
        self.token=None
        context=ssl.create_default_context(cafile=ca)
        context.minimum_version=ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(cert,key)
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=context))
    def request(self,path,data):
        headers={"Content-Type":"application/json"}
        if self.token:
            headers["Authorization"]="Bearer "+self.token
        req=urllib.request.Request(self.url+path,json.dumps(data).encode(),headers,method="POST")
        try:
            with self.opener.open(req,timeout=15) as result:
                body=result.read(1048577)
                if len(body)>1048576:
                    raise ValueError("Respuesta demasiado grande")
                return json.loads(body)
        except urllib.error.HTTPError as error:
            if error.code==409:
                raise RevisionConflict("Recargue el informe antes de guardar") from None
            if error.code==403:
                raise PermissionError("Acceso denegado") from None
            raise RuntimeError("Solicitud rechazada") from None
    def login(self,username,password):
        self.token=None
        self.token=self.request("/v1/login",{"usuario":username,"password":password})["token"]
    def list_expedients(self,after=0):
        return self.request("/v1/expedientes",{"after":after})
    def list_reports(self,student_id,after=0):
        return self.request("/v1/expediente/informes",{"id":student_id,"after":after})
    def report_history(self,report_id,after=0):
        return self.request("/v1/informe/historial",{"id":report_id,"after":after})
    def finalize_report(self,report_id,revision):
        return self.request("/v1/informe/validar",{"id":report_id,"revision":revision})
    def restore_revision(self,report_id,source,revision):
        return self.request("/v1/informe/recuperar",{"id":report_id,"origen":source,"revision":revision})
    def create_report(self,student_id,kind,previous_id=None):
        return self.request("/v1/informe/crear",{"id":student_id,"tipo":kind,"previo":previous_id})
    def authorize_print(self,report_id,revision):
        return self.request("/v1/informe/imprimir",{"id":report_id,"revision":revision})
    def authorize_export(self,report_id,revision,fmt):
        return self.request("/v1/informe/exportar",{"id":report_id,"revision":revision,"formato":fmt})
    def read_report(self,report_id):
        return self.request("/v1/informe/leer",{"id":report_id})
    def save_report(self,report_id,revision,content):
        return self.request("/v1/informe/guardar",{"id":report_id,"revision":revision,"contenido":content})
    def logout(self):
        try:
            if self.token:
                self.request("/v1/logout",{})
        finally:
            self.token=None

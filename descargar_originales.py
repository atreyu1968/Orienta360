"""Descarga voluntaria de anexos públicos. No lee ni transmite expedientes."""
import argparse
import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from catalogo import EOEP, DIV, PROT

SOURCES = {"eoep": EOEP, "diversidad": DIV, "bienestar": PROT}
HOSTS = {"www.gobiernodecanarias.org", "gobiernodecanarias.org",
         "www3.gobiernodecanarias.org", "www2.gobiernodecanarias.org",
         "www.extr.gobiernodecanarias.org"}
MAX_BYTES = 30 * 1024 * 1024
EXTENSIONS = {".pdf", ".docx", ".odt", ".doc", ".xlsx", ".ods"}
def allowed(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname in HOSTS and not p.username and not p.password and p.port in (None,443)

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise ValueError("Redirección fuera de los dominios oficiales autorizados")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(url, limit=MAX_BYTES):
    if not allowed(url):
        raise ValueError("Origen no autorizado")
    opener = build_opener(SafeRedirect())
    with opener.open(Request(url, headers={"User-Agent":"Orienta360-catalogo-publico/0.2"}), timeout=30) as response:
        if not allowed(response.geturl()):
            raise ValueError("Destino no autorizado")
        data = response.read(limit+1)
        if len(data)>limit:
            raise ValueError("Archivo demasiado grande")
        return data, response.geturl()

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.current = None
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.current = [dict(attrs).get("href",""), []]
    def handle_data(self, data):
        if self.current is not None:
            self.current[1].append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            href, parts = self.current
            self.links.append((href, " ".join(" ".join(parts).split())))
            self.current = None

def discover(base, html):
    parser=Links()
    parser.feed(html)
    seen=set()
    for href,label in parser.links:
        url=urljoin(base,href)
        ext=Path(urlsplit(url).path).suffix.lower()
        if re.match(r"^(anexo|adenda)\b",label,re.I) and allowed(url) and ext in EXTENSIONS and url not in seen:
            seen.add(url)
            yield label,url,ext

def signature_ok(data, ext):
    if ext==".pdf":
        return data.startswith(b"%PDF-")
    if ext==".doc":
        return data.startswith(bytes.fromhex("D0CF11E0A1B11AE1"))
    return data.startswith(b"PK\x03\x04")

def download(root):
    root.mkdir(parents=True, exist_ok=True)
    records=[]
    for group,source in SOURCES.items():
        try:
            html,base=fetch(source,2*1024*1024)
            found=list(discover(base,html.decode("utf-8-sig",errors="replace")))
            if not found:
                records.append(dict(group=group,source=source,status="Sin enlaces compatibles: revisión manual"))
            for number,(label,url,ext) in enumerate(found,1):
                row=dict(group=group,title=label,index=source,url=url,status="pendiente de revisión profesional")
                try:
                    data,final=fetch(url)
                    if not signature_ok(data,ext):
                        raise ValueError("Firma del formato no reconocida")
                    digest=hashlib.sha256(data).hexdigest()
                    name=f"{group}-{number:02d}-{digest[:12]}{ext}"
                    target=root/name
                    if not target.exists():
                        with tempfile.NamedTemporaryFile(dir=root,delete=False) as tmp:
                            tmp.write(data)
                            pending=Path(tmp.name)
                        pending.replace(target)
                    row.update(file=name,sha256=digest,final_url=final,downloaded_at=datetime.now(timezone.utc).isoformat())
                except Exception as exc:
                    row.update(status="Error de descarga",error=str(exc))
                records.append(row)
        except Exception as exc:
            records.append(dict(group=group,source=source,status="Error de índice",error=str(exc)))
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    manifest=root/("manifest-"+stamp+".json")
    manifest.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Manifest:",manifest)
    print("Descargados o ya existentes:",sum("file" in r for r in records))
    print("Incidencias:",sum("file" not in r for r in records))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destino",type=Path,required=True,help="Carpeta local institucional para originales públicos")
    p.add_argument("--confirmar",action="store_true",help="Autorizar conexión a los índices públicos")
    args=p.parse_args()
    if not args.confirmar:
        p.error("La descarga requiere --confirmar; no hay conexiones automáticas")
    download(args.destino)

"""Biblioteca local de originales públicos. No accede a expedientes."""
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime,timezone
from descargar_originales import fetch,signature_ok

BASE="https://www.gobiernodecanarias.org/cmsgob1/export/sites/educacion/web/_galerias/descargas/otros/"
ORIGINALS={
 "EOEP-V":("Valoración conjunta EOEP","anexo-v-solicitud-valoracion-conjunta-eoep.pdf",14,"Revisión parcial: ficha de identificación; anexos específicos pendientes."),
 "EOEP-VIII":("Consentimiento informado","anexo-viii-consentimiento-informado.pdf",1,"Campos y firmas de representantes; no inferir consentimiento."),
 "EOEP-IX":("Acta de competencia curricular","anexo-ix-acta-nivel-competencial-referente-curricular.pdf",7,"Revisión parcial: matrices por etapa pendientes."),
 "DIV-3A":("Acuerdo PROMECO","anexo_3a.pdf",1,"Identificación, compromisos y firmas de las partes."),
 "DIV-3B":("Idoneidad PDC","anexo_3b.pdf",1,"Competencias clave y propuesta del equipo docente."),
 "DIV-3C":("Acuerdo PDC","anexo_3c.pdf",1,"Identificación, curso del programa, compromisos y firmas.")
}
def root_path():
    return Path(os.environ.get("LOCALAPPDATA",Path.home()/".local"/"share"))/"Orienta360"/"originales-publicos"

def source(code):
    return BASE+ORIGINALS[code][1]

def versions(root,code):
    if code not in ORIGINALS:
        raise ValueError("Código no reconocido.")
    root=Path(root)
    result=[]
    for p in sorted(root.glob(code+"-*.json")):
        try:
            row=json.loads(p.read_text(encoding="utf-8"))
            digest=row["sha256"]
            if row["codigo"]!=code or row["url"]!=source(code) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
                continue
            pdf=root/(code+"-"+digest+".pdf")
            if pdf.is_file() and pdf.stat().st_size<=30*1024*1024:
                data=pdf.read_bytes()
                if signature_ok(data,".pdf") and hashlib.sha256(data).hexdigest()==digest:
                    result.append((row,pdf))
        except (OSError,ValueError,TypeError,KeyError):
            continue
    return sorted(result,key=lambda r:r[0].get("fecha",""),reverse=True)

def download_one(root,code,confirmed=False):
    if not confirmed:
        raise ValueError("Se requiere autorización expresa de la conexión pública.")
    url=source(code)
    data,final=fetch(url)
    if not signature_ok(data,".pdf"):
        raise ValueError("La descarga no parece un PDF.")
    digest=hashlib.sha256(data).hexdigest()
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    name=code+"-"+digest
    pdf=root/(name+".pdf")
    meta=root/(name+".json")
    if pdf.exists():
        if hashlib.sha256(pdf.read_bytes()).hexdigest()!=digest:
            raise ValueError("Original local alterado; no se sobrescribe.")
    else:
        with pdf.open("xb") as f:
            f.write(data)
    row=dict(codigo=code,url=url,url_final=final,sha256=digest,fecha=datetime.now(timezone.utc).isoformat(),
             curso="2026-2027",estado="Original descargado; validación profesional pendiente")
    if not meta.exists():
        with meta.open("x",encoding="utf-8") as f:
            json.dump(row,f,ensure_ascii=False,indent=2)
    return pdf

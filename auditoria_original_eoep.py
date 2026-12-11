"""Auditoría independiente del índice EOEP y anexos VIII/IX públicos.
No abre expedientes. No presume vigencia de un PDF por su nombre ni lo incorpora al almacén.
"""
import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from descargar_originales import fetch, discover, signature_ok
INDEX="https://www.gobiernodecanarias.org/educacion/web/servicios/eoep/instrucciones-de-organizacion-y-funcionamiento/"
EXPECTED={"EOEP-VIII":r"^anexo\s+VIII\b.*consentimiento\s+informado",
          "EOEP-IX":r"^anexo\s+IX\b.*(?:nivel\s+competencial|referente\s+curricular)"}
def candidates(base,html):
    # La presencia de un curso en el índice no acredita por sí sola el curso del PDF.
    from html.parser import HTMLParser
    class Visible(HTMLParser):
        def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
        def handle_data(self,data):self.parts.append(data)
    p=Visible();p.feed(html)
    plain=" ".join(" ".join(p.parts).split())
    current=bool(re.search(r"curso(?:\s+escolar)?\s+2026\s*[-/]\s*2027",plain,re.I))
    found={}
    for code,pattern in EXPECTED.items():
        matches=[(label,url) for label,url,ext in discover(base,html) if ext==".pdf" and re.search(pattern,label,re.I)]
        if len(matches)!=1:raise ValueError("Enlace ausente o ambiguo: "+code)
        found[code]=matches[0]
    return current,found

def inspect_pdf(data,out,code):
    import pypdfium2 as pdfium
    if not signature_ok(data,".pdf"):raise ValueError("No es un PDF.")
    doc=pdfium.PdfDocument(data)
    try:
        if not 1<=len(doc)<=20:raise ValueError("Número de páginas fuera del límite de auditoría.")
        pages=[]
        for i in range(len(doc)):
            page=doc[i]
            try:
                w,h=page.get_size()
                if not 100<=w<=1500 or not 100<=h<=1800:raise ValueError("Tamaño de página no admitido.")
                tp=page.get_textpage()
                try:raw=tp.get_text_range()
                finally:tp.close()
                bmp=page.render(scale=1.5)
                try:bmp.to_pil().convert("RGB").save(out/f"{code}-pagina-{i+1:02}.png")
                finally:bmp.close()
                pages.append({"page":i+1,"width":w,"height":h,"rotation":page.get_rotation(),
                              "text":raw[:24000]})
            finally:page.close()
    finally:doc.close()
    normalized=" ".join(" ".join(p["text"] for p in pages).upper().split())
    required=("ANEXO VIII","CONSENTIMIENTO INFORMADO","NO CONSIENTE") if code=="EOEP-VIII" else ("ANEXO IX","CURRICULAR")
    if any(a not in normalized for a in required):raise ValueError("Anclas del modelo no reconocidas.")
    return pages

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    report={"ok":False,"index":INDEX,"index_current":False,"visual_review":"pendiente",
            "scope":"Descarga y cotejo de fuentes públicas. No acredita vigencia ni habilita exportación.", "documents":{}}
    try:
        raw,base=fetch(INDEX,2*1024*1024)
        current,found=candidates(base,raw.decode("utf-8-sig",errors="replace"))
        report.update(index_current=current,index_final=base,index_sha256=sha256(raw).hexdigest())
        if not current:raise ValueError("El índice recibido no identifica el curso 2026-2027. No se habilita el documento.")
        for code,(label,url) in found.items():
            entry={"label":label,"url":url,"ok":False}
            report["documents"][code]=entry
            try:
                data,final=fetch(url)
                digest=sha256(data).hexdigest()
                entry.update(final_url=final,sha256=digest)
                pages=inspect_pdf(data,out,code)
                (out/(code+"-original.pdf")).write_bytes(data)
                (out/(code+"-texto.json")).write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding="utf-8")
                entry.update(ok=True,pages=len(pages),visual_review="pendiente")
            except Exception as exc:entry["error"]=type(exc).__name__+": "+str(exc)
        report["ok"]=len(report["documents"])==2 and all(r["ok"] for r in report["documents"].values())
        if report["documents"].get("EOEP-VIII",{}).get("ok"):
            try:
                from auditoria_consentimiento import examples
                report["consentimiento_demo"]=examples(out/"EOEP-VIII-original.pdf",out)
            except Exception as exc:
                report["consentimiento_demo"]={"ok":False,"error":type(exc).__name__+": "+str(exc)}
    except Exception as exc:report["error"]=type(exc).__name__+": "+str(exc)
    (out/"auditoria-eoep.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True,indent=2))
    return 0 if report["ok"] else 1
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirmar-descarga-publica",action="store_true",required=True)
    p.add_argument("--salida",required=True)
    raise SystemExit(run(p.parse_args().salida))

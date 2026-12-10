"""Auditoría del anexo público 3B. Nunca abre almacenes ni expedientes.
Requiere conexión expresa al portal oficial. Produce copias ficticias y PNG para revisión visual.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from originales import download_one,source
from anexo_visual import render,CROP,W,H
from configuracion import COMPETENCIAS
import pypdfium2 as pdfium
from PIL import Image,ImageDraw

def sample(choice):
    return {"id":1,"codigo":"AUX-DIV-3B","estado":"revisado","contenido":{
      "cial":"Z00Z00001Z","nombre":"FICTICIO UNO","apellidos":"PRUEBA","curso":"2026-2027",
      "grupo":"A","nivel":3,"campos":{"Tutor/a (ficticio)":"FICTICIO TUTOR",
      **dict(zip(COMPETENCIAS,("PA","AD","MA","EX","PA","AD","MA","EX"))),
      "Año de PDC determinado por equipo docente":choice}}}
def page_image(data):
    doc=pdfium.PdfDocument(data)
    try:
        if len(doc)!=1: raise ValueError("Se requiere una sola página.")
        page=doc[0]
        try:
            tp=page.get_textpage()
            try: raw=tp.get_text_range()
            finally: tp.close()
            bitmap=page.render(scale=3)
            try: img=bitmap.to_pil().convert("RGB")
            finally: bitmap.close()
        finally: page.close()
    finally: doc.close()
    return img,raw
def crop(img):
    return img.crop(tuple(round(v*(img.width/W if i%2==0 else img.height/H)) for i,v in enumerate(CROP)))
def verify(output):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=False)
    report={"ok":False,"source":source("DIV-3B"),"visual_review":"pendiente",
            "scope":"Render técnico sobre original público, datos ficticios; no acredita fidelidad ni validez administrativa."}
    try:
        with TemporaryDirectory(prefix="orienta-original-") as tmp:
            original=download_one(tmp,"DIV-3B",confirmed=True)
            data=original.read_bytes()
            digest=sha256(data).hexdigest()
            report["sha256"]=digest
            original_img,raw=page_image(data)
            # Confirmar que se ha recibido el modelo de referencia y no otra página.
            normalized=" ".join(raw.upper().split())
            for key in ("ANEXO 3B","2026-2027","IDONEIDAD","PRIMER AÑO","SEGUNDO AÑO"):
                if key not in normalized: raise ValueError("Original incompatible: "+key)
            crop(original_img).save(output/"original-cuerpo.png")
            checks=[]
            for i,choice in enumerate(("Primer año","Segundo año"),1):
                payload=render(data,digest,sample(choice))
                image,text=page_image(payload)
                text=" ".join(text.upper().split())
                for marker in ("SIN VALIDEZ","FICTICIO UNO PRUEBA","FICTICIO TUTOR","NO FIRMAR NI TRAMITAR",digest.upper()):
                    if marker not in text: raise AssertionError("Marcador ausente: "+marker)
                (output/f"DEMO-3B-{i}.pdf").write_bytes(payload)
                image.save(output/f"DEMO-3B-{i}.png")
                # Comparación visual en la región de formulario, sin el bloque de certificación.
                a=crop(original_img)
                b=crop(image)
                if a.size!=b.size: b=b.resize(a.size)
                gap=24
                panel=Image.new("RGB",(a.width*2+gap,a.height+44),"#ffffff")
                draw=ImageDraw.Draw(panel)
                draw.text((8,12),"ORIGINAL PUBLICO - cuerpo",fill="#202020")
                draw.text((a.width+gap+8,12),f"DEMO - {choice}",fill="#202020")
                panel.paste(a,(0,44))
                panel.paste(b,(a.width+gap,44))
                panel.save(output/f"comparacion-{i}.png")
                checks.append({"choice":choice,"pdf_created":True,"markers_ok":True})
            if sha256(original.read_bytes()).hexdigest()!=digest:
                raise AssertionError("Se modificó el original.")
            report.update(ok=True,checks=checks,original_intact=True)
    except Exception as exc:
        report["error"]=type(exc).__name__+": "+str(exc)
    finally:
        (output/"auditoria-original.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True,indent=2))
    return 0 if report["ok"] else 1

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirmar-descarga-publica",action="store_true",required=True)
    parser.add_argument("--salida",required=True)
    args=parser.parse_args()
    raise SystemExit(verify(args.salida))

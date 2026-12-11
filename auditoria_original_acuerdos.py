"""Descarga pública y generación de ejemplos 3A/3C, sin consultar expedientes."""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from originales import download_one,source
from anexos_acuerdo_visual import render,CROP,W,H
from auditoria_original_3b import page_image

def sample(code,choice=None):
    f={"Director/a (ficticio)":"FICTICIO DIRECCION","Representante legal (ficticio)":"FICTICIO REPRESENTANTE",
       "DNI de prueba":"DEMO-001","Domicilio de notificación ficticio":"DEMO-DOMICILIO","Lugar de firma previsto":"DEMO-MUNICIPIO"}
    if code=="DIV-3C":f["Año de PDC acordado"]=choice
    return {"codigo":"AUX-"+code,"estado":"revisado","contenido":{"curso":"2026-2027","cial":"Z00Z00001Z",
       "nombre":"FICTICIO UNO","apellidos":"PRUEBA","nivel":3,"centro":{"denominacion":"IES FICTICIO"},"campos":f}}
def crop(im):
    return im.crop(tuple(round(v*(im.width/W if i%2==0 else im.height/H)) for i,v in enumerate(CROP)))
def verify(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    report={"ok":False,"visual_review":"pendiente","scope":"Solo datos ficticios; no valida firmas, consentimiento ni fidelidad visual.","originales":{}}
    with TemporaryDirectory(prefix="orienta-acuerdos-") as tmp:
        for code in ("DIV-3A","DIV-3C"):
            record={"source":source(code),"ok":False}
            report["originales"][code]=record
            try:
                path=download_one(tmp,code,confirmed=True)
                data=path.read_bytes();digest=sha256(data).hexdigest()
                record["sha256"]=digest
                im,_=page_image(data)
                crop(im).save(output/(code+"-original.png"))
                checks=[]
                for i,choice in enumerate((None,) if code=="DIV-3A" else ("Primer año","Segundo año"),1):
                    payload=render(data,digest,sample(code,choice),audit=True)
                    image,raw=page_image(payload)
                    raw=" ".join(raw.upper().split())
                    for marker in ("SIN VALIDEZ","FICTICIO UNO PRUEBA","FICTICIO DIRECCION","FICTICIO REPRESENTANTE","IES FICTICIO","DEMO-001","DEMO-DOMICILIO","DEMO-MUNICIPIO","NO FIRMAR NI TRAMITAR",digest.upper()):
                        if marker not in raw:raise AssertionError("Marcador ausente: "+marker)
                    name=f"DEMO-{code}-{i}"
                    (output/(name+".pdf")).write_bytes(payload)
                    image.save(output/(name+".png"))
                    checks.append({"choice":choice,"markers_ok":True})
                if sha256(path.read_bytes()).hexdigest()!=digest:raise AssertionError("Original modificado.")
                record.update(ok=True,checks=checks,original_intact=True)
            except Exception as exc:record["error"]=type(exc).__name__+": "+str(exc)
    report["ok"]=all(r["ok"] for r in report["originales"].values())
    (output/"auditoria-acuerdos.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True,indent=2))
    return 0 if report["ok"] else 1
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirmar-descarga-publica",action="store_true",required=True)
    p.add_argument("--salida",required=True)
    raise SystemExit(verify(p.parse_args().salida))

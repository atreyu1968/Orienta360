"""Prueba del VIII sobre el original auditado, sin abrir expedientes."""
from hashlib import sha256
from pathlib import Path
from consentimiento_visual import render,SOURCE_SHA
from auditoria_original_3b import page_image

def sample(choice="Pendiente",second=False):
    return {"codigo":"AUX-EOEP-VIII","estado":"revisado","contenido":{
        "curso":"2026-2027","cial":"Z00Z00001Z","nombre":"FICTICIO UNO","apellidos":"PRUEBA",
        "centro":{"denominacion":"IES FICTICIO"},
        "campos":{"Responsable legal 1 (ficticio)":"FICTICIO REPRESENTANTE UNO","DNI de prueba 1":"DEMO-001",
                  "Responsable legal 2 (ficticio)":"FICTICIO REPRESENTANTE DOS" if second else "",
                  "DNI de prueba 2":"DEMO-002" if second else "",
                  "Lugar de firma previsto":"DEMO-MUNICIPIO","Opción comunicada para el ejemplo":choice}}}

def examples(source,out):
    source=Path(source);out=Path(out)
    data=source.read_bytes()
    digest=sha256(data).hexdigest()
    if digest!=SOURCE_SHA:raise ValueError("Original distinto del cotejado.")
    checks=[]
    for second in (False,True):
        variants=[render(data,digest,sample(choice,second)) for choice in ("Pendiente","Consiente","No consiente")]
        if not variants[0]==variants[1]==variants[2]:
            raise AssertionError("La opción comunicada altera la copia visual.")
        image,raw=page_image(variants[0])
        for marker in ("FICTICIO REPRESENTANTE UNO","DEMO-001","FICTICIO UNO PRUEBA","IES FICTICIO","DEMO-MUNICIPIO","NO FIRMAR NI TRAMITAR",digest):
            if marker not in raw:raise AssertionError("Marcador ausente: "+marker)
        if ("DEMO-002" in raw)!=second:raise AssertionError("Segundo representante no coincide.")
        name="DEMO-VIII-"+("dos" if second else "uno")
        (out/(name+".pdf")).write_bytes(variants[0])
        image.save(out/(name+".png"))
        checks.append({"representantes":2 if second else 1,"opciones_identicas":True,"pdf_generado":True})
    if sha256(source.read_bytes()).hexdigest()!=digest:raise AssertionError("Original modificado.")
    return {"ok":True,"sha256":digest,"checks":checks,"visual_review":"pendiente"}

"""Persistencia de selecciones manuales IX.C/IX.D en el JSON del informe cifrado.
No convierte calificaciones ni sustituye los referentes narrativos anteriores.
"""
from referente_ix_matriz import TABLES,COMP,SOURCE_SHA,prepare
from redaccion_local import fingerprint
import json

VARIANTS={"AUX-REF-ESO":"IX.C","AUX-REF-PDC":"IX.D"}
VERSION=1

def subject_tables(code):
    variant=VARIANTS.get(code)
    if not variant:raise ValueError("Ficha de referente curricular requerida.")
    return {k:v for k,v in TABLES.items() if v["variant"]==variant and not k.endswith("-COMP")}

def pack(code,values,subjects):
    if code not in VARIANTS:raise ValueError("Matriz no aplicable.")
    if not isinstance(subjects,(list,tuple)):raise ValueError("Selecciones no válidas.")
    tables=subject_tables(code)
    for s in subjects:
        if type(s) is not dict or s.get("tabla") not in tables:
            raise ValueError("Solo selecciones de materias o ámbitos de esta variante.")
    variant=VARIANTS[code]
    # Las competencias tienen una sola fuente: los campos estructurados del editor.
    rows=prepare(variant,subjects)
    clean=[{k:r[k] for k in ("tabla","columna","nivel")} for r in rows]
    clean.sort(key=lambda r:(r["tabla"],r["columna"]))
    comp=[]
    for i,k in enumerate(COMP):
        level=values["Último nivel adecuado "+k]
        if level and level!="Sin valorar":
            comp.append({"tabla":variant+"-COMP","columna":i,"nivel":level})
    prepare(variant,comp)
    return {"version":VERSION,"variante":variant,"sha256_original":SOURCE_SHA,"materias":clean,"competencias":comp}

def validate_stored(code,values,data):
    if type(data) is not dict or set(data)!={"version","variante","sha256_original","materias","competencias"}:
        raise ValueError("Formato de matriz incompatible.")
    expected=pack(code,values,data["materias"])
    if data!=expected:raise ValueError("Matriz no coincide con los campos o la versión de referencia.")
    return expected

def summary(code,values,data):
    m=validate_stored(code,values,data)
    rows=prepare(m["variante"],m["materias"])
    lines=[r["tabla"]+" · "+r["materia"]+": "+r["nivel"] for r in rows]
    return "\n".join(lines) or "Sin materias o ámbitos marcados."

def change(old,new,revision):
    def h(v):return fingerprint(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")))
    if old==new:return None
    return {"revision":revision,"antes":h(old),"despues":h(new)}

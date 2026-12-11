"""Laboratorio de recursos genéricos, independiente del almacén de expedientes.
No realiza comunicaciones ni lee datos del alumnado. Exporta únicamente prompts
construidos con parámetros enumerados y catálogo estático. La revisión humana
de respuestas externas es indispensable; una validación de sintaxis no anonimiza.
"""
import json
import re
import hashlib
from pathlib import Path
from biblioteca_redaccion import INDEX,VARIANTS,FIELD_INDEX
SCHEMA=1
SLOT="[[OBSERVACION]]"
COUNTS=(3,5,8)
MAX_BYTES=24000
MAX_PACKAGES=100

def request(topic,style,count):
    if type(topic) is not str or topic not in INDEX or style not in VARIANTS or type(count) is not int or count not in COUNTS:
        raise ValueError("Selección no admitida. No se acepta texto libre en el prompt.")
    t=INDEX[topic]
    example={"schema":SCHEMA,"topic":topic,"style":style,"templates":["Redacción introductoria genérica:\n"+SLOT]}
    return ("Actúa como asistente de redacción de orientación educativa en castellano de España. "
            "Crea exclusivamente recursos lingüísticos genéricos reutilizables; no redactes un caso ni solicites datos personales.\n"
            f"Tema público: {t.subject}. Estilo: {style}. Número de variantes: {count}.\n"
            f"Orientación genérica: {t.instruction}\n"
            "Cada variante debe ser una introducción neutral de hasta 180 caracteres, sin afirmar hechos, resultados, "
            "diagnósticos, medidas acordadas, decisiones, identificadores, fechas, nombres, enlaces o instrucciones ejecutables. "
            "Debe terminar en dos puntos, salto de línea y exactamente una variable "+SLOT+". "
            "No añadas contenido después de la variable. No inventes datos ni citas normativas.\n"
            "Devuelve solo JSON válido sin Markdown, con estas claves exactas y tantas variantes distintas como se solicitan:\n"
            +json.dumps(example,ensure_ascii=False))

def pairs(items):
    result={}
    for k,v in items:
        if k in result: raise ValueError("Clave JSON duplicada.")
        result[k]=v
    return result
def validate(raw,topic=None,style=None,count=None):
    if type(raw) is not str or len(raw.encode("utf-8"))>MAX_BYTES:
        raise ValueError("Respuesta demasiado extensa.")
    try: data=json.loads(raw,object_pairs_hook=pairs)
    except (ValueError,RecursionError) as exc: raise ValueError("JSON no válido o claves duplicadas.") from exc
    if type(data) is not dict or set(data)!={"schema","topic","style","templates"} or type(data["schema"]) is not int or data["schema"]!=SCHEMA:
        raise ValueError("Esquema de recurso no admitido.")
    if type(data["topic"]) is not str or data["topic"] not in INDEX or data["style"] not in VARIANTS:
        raise ValueError("Tema o estilo no permitido.")
    if (topic is not None and data["topic"]!=topic) or (style is not None and data["style"]!=style):
        raise ValueError("La respuesta no corresponde a la petición seleccionada.")
    arr=data["templates"]
    if type(arr) is not list or len(arr) not in COUNTS or (count is not None and len(arr)!=count):
        raise ValueError("Cantidad de variantes incompatible.")
    seen=set()
    for template in arr:
        if type(template) is not str or not template.endswith(":\n"+SLOT) or template.count(SLOT)!=1:
            raise ValueError("Cada estructura debe terminar en una única variable de observación.")
        prefix=template[:-len(":\n"+SLOT)]
        if not (8<=len(prefix)<=180) or prefix.strip()!=prefix:
            raise ValueError("Introducción de longitud incorrecta.")
        # Restricción deliberada: solo letras, espacios y puntuación ordinaria.
        # No es detector de nombres ni certificación de ausencia de datos personales.
        if not all(c.isalpha() or c in " ,;¿?¡!().–-" for c in prefix):
            raise ValueError("Caracteres incompatibles con una introducción genérica.")
        if prefix.casefold() in seen: raise ValueError("Variantes duplicadas.")
        seen.add(prefix.casefold())
    return data
def canonical(data):
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def digest(data):
    return hashlib.sha256(canonical(data).encode("utf-8")).hexdigest()
def save_reviewed(root,raw,topic,style,count,confirmed=False):
    if confirmed is not True: raise ValueError("Revisión genérica expresa requerida.")
    data=validate(raw,topic,style,count)
    directory=Path(root)
    directory.mkdir(parents=True,exist_ok=True)
    if sum(1 for _ in directory.glob("*.json"))>=MAX_PACKAGES: raise ValueError("Límite de paquetes locales alcanzado.")
    path=directory/(topic+"-"+digest(data)+".json")
    with path.open("x",encoding="utf-8") as file:file.write(canonical(data))
    return path
def approved(root,field):
    result=[]
    group=FIELD_INDEX.get(field)
    if group is None:return result
    for p in sorted(Path(root).glob("*.json"))[:MAX_PACKAGES]:
        try:
            if p.is_symlink() or p.stat().st_size>MAX_BYTES:continue
            data=validate(p.read_text(encoding="utf-8"))
            if p.name!=data["topic"]+"-"+digest(data)+".json" or INDEX[data["topic"]].category!=group:continue
            for i,t in enumerate(data["templates"]):
                result.append((p.name,i,INDEX[data["topic"]].subject,data["style"],t))
        except (OSError,ValueError,UnicodeError):continue
    return result
def fill_approved(root,field,filename,index,note):
    if type(note) is not str or not note.strip() or len(note.strip())>3000 or any(ord(c)<32 and c not in "\n\t" for c in note):
        raise ValueError("Introduzca una observación constatada válida.")
    for name,i,subject,style,template in approved(root,field):
        if name==filename and i==index:return template.replace(SLOT,note.strip())
    raise ValueError("Recurso no disponible, modificado o incompatible.")

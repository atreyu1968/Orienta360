"""Contrato de informes internos sintéticos; no acepta texto libre ni datos reales."""
from document_models import TEMPLATES as INTERNAL_TEMPLATES
from aux_psychology import MODELS as PSI_MODELS, PIP, PROP, DICT, UPDATE
from aux_guidance import MODELS as GUIDANCE_MODELS, FAM

AUX_TEMPLATES={**PSI_MODELS,FAM:GUIDANCE_MODELS[FAM]}
TEMPLATES={**INTERNAL_TEMPLATES,**AUX_TEMPLATES}
PREVIOUS_REQUIRED=(UPDATE,FAM)
PREVIOUS_TYPES=(PROP,DICT,UPDATE)

VALUES=("","DEMO · Ejemplo A","DEMO · Ejemplo B","DEMO · Ejemplo C")
TITLES={code:"DEMO · "+title for code,(title,_) in TEMPLATES.items()}
BY_TITLE={title:code for code,title in TITLES.items()}

def field_values(code,field):
    if code==FAM and field=="Hora de reunión HH:MM":
        return ("","09:00","10:30","12:00")
    if code==FAM and field=="Posición familiar expresada":
        return ("","Conformidad expresada","Discrepancia expresada","Sin opinión recabada")
    return VALUES

def empty_payload(code):
    if code not in TEMPLATES:
        raise ValueError("Modelo desconocido")
    return {"modelo":code,"version":1,"campos":dict.fromkeys(TEMPLATES[code][1],"")}

def validate_payload(title,content,complete=False):
    code=BY_TITLE.get(title)
    if code is None:
        if content=={} and not complete:
            return
        if not isinstance(content,dict) or set(content)!={"demo"} or content["demo"] not in ("A","B","C"):
            raise ValueError("Contenido DEMO incorrecto")
        return
    if content=={} and not complete:
        return
    if not isinstance(content,dict) or set(content)!={"modelo","version","campos"} or content["modelo"]!=code or type(content["version"]) is not int or content["version"]!=1:
        raise ValueError("Modelo o versión incompatibles")
    fields=content["campos"]
    if not isinstance(fields,dict) or set(fields)!=set(TEMPLATES[code][1]):
        raise ValueError("Apartados incompatibles")
    if any(not isinstance(value,str) or value not in field_values(code,key) for key,value in fields.items()):
        raise ValueError("Solo valores sintéticos permitidos")
    if complete and not all(fields.values()):
        raise ValueError("Apartados pendientes")

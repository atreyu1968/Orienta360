"""Contrato de informes internos sintéticos; no acepta texto libre ni datos reales."""
from document_models import TEMPLATES

VALUES=("","DEMO · Ejemplo A","DEMO · Ejemplo B","DEMO · Ejemplo C")
TITLES={code:"DEMO · "+title for code,(title,_) in TEMPLATES.items()}
BY_TITLE={title:code for code,title in TITLES.items()}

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
    if any(not isinstance(value,str) or value not in VALUES for value in fields.values()):
        raise ValueError("Solo valores sintéticos permitidos")
    if complete and not all(fields.values()):
        raise ValueError("Apartados pendientes")

"""Contrato de informes internos sintéticos; no acepta texto libre ni datos reales."""
from document_models import TEMPLATES as INTERNAL_TEMPLATES
from aux_psychology import MODELS as PSI_MODELS, PIP, PROP, DICT, UPDATE
from aux_guidance import MODELS as GUIDANCE_MODELS, FAM, CO2, CO3, COF, REFS
from aux_documents import MODELS as ALL_AUX, options as aux_options, validate_definition

PSYCHOLOGY_TYPES=tuple(PSI_MODELS)+(FAM,)
AUX_TEMPLATES=ALL_AUX
ANNUAL_TYPES=('AUX-EOEP-VIII','AUX-DIV-3A','AUX-DIV-3B','AUX-DIV-3C',*REFS)
OPTIONAL_SECOND=('Responsable legal 2 (ficticio)','DNI de prueba 2')

def eligible(code,stage,level,year):
    if code not in AUX_TEMPLATES:
        return True
    if code in ANNUAL_TYPES and year!=2026:
        return False
    if code in PSYCHOLOGY_TYPES:
        return stage in ('ESO','BACH')
    if code=='AUX-EOEP-VIII':
        return True
    if stage!='ESO':
        return False
    if code==CO2:
        return level=='2'
    if code==CO3:
        return level=='3'
    return True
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
    if code in AUX_TEMPLATES:
        opts=aux_options(code,field)
        if opts:
            return ("",*opts)
        if field.startswith("DNI de prueba"):
            return ("","DEMO-001","DEMO-002")
        if "(ficticio)" in field:
            return ("","FICTICIO Persona A","FICTICIO Persona B")
        if code==CO3 and field=="Itinerario acordado por equipo docente":
            return ("","CFGB")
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
    if code in AUX_TEMPLATES:
        validate_definition(code,fields,review=complete)
    elif complete and not all(fields.values()):
        raise ValueError("Apartados pendientes")

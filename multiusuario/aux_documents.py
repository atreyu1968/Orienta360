# Definiciones de formularios_aux.py (blob 48b63afea84f36a2f5ad3f95cead2e331fdbb13d); se excluye el contexto SQLite.
"""Asistentes auxiliares cotejados con anexos públicos 2026-2027.
No reproducen ni sustituyen el documento oficial; no autorizan decisiones ni firmas.
"""
from document_models import COMPETENCIAS,LEVELS
from document_models import public_reference as source
import aux_psychology as psi
import aux_guidance as ori

COMMON=("Director/a (ficticio)","Representante legal (ficticio)","DNI de prueba","Domicilio de notificación ficticio","Lugar de firma previsto")
MODELS={
 "AUX-EOEP-VIII":("Ficha preparatoria — consentimiento informado",("Responsable legal 1 (ficticio)","DNI de prueba 1","Responsable legal 2 (ficticio)","DNI de prueba 2","Lugar de firma previsto","Opción comunicada para el ejemplo")),
 "AUX-DIV-3A":("Ficha preparatoria — acuerdo PROMECO",COMMON),
 "AUX-DIV-3B":("Ficha preparatoria — idoneidad PDC",("Tutor/a (ficticio)",*COMPETENCIAS,"Año de PDC determinado por equipo docente")),
 "AUX-DIV-3C":("Ficha preparatoria — acuerdo PDC",COMMON+("Año de PDC acordado",))
}
MODELS.update(psi.MODELS)
MODELS.update(ori.MODELS)
CHOICES={"Opción comunicada para el ejemplo":("Pendiente","Consiente","No consiente"),
         "Año de PDC determinado por equipo docente":("Primer año","Segundo año"),
         "Año de PDC acordado":("Primer año","Segundo año"),
         **{k:LEVELS for k in COMPETENCIAS}}
def metadata(code):
    if code in ori.MODELS:
        return ori.metadata(code)
    if code in psi.MODELS:
        return psi.metadata(code)
    annex=code.removeprefix("AUX-")
    return {"anexo":annex,"url":source(annex),"curso_fuente":"2026-2027",
            "cotejo":"2026-12-10","estado":"Ficha auxiliar; original y firma pendientes"}
def validate(code,values,review=False):
    if code in ori.MODELS:
        ori.validate(code,values,review)
    for k,v in values.items():
        if k in CHOICES and v and v not in CHOICES[k]:
            raise ValueError("Opción no reconocida: "+k)
        if "(ficticio)" in k and v and not v.startswith("FICTICIO "):
            raise ValueError("Introduzca exclusivamente nombres que comiencen por FICTICIO.")
        if k.startswith("DNI de prueba") and v and not v.startswith("DEMO-"):
            raise ValueError("Use un identificador de prueba DEMO-, nunca un DNI real.")
    if review:
        if code=="AUX-EOEP-VIII":
            # La segunda representación puede no corresponder; no inventarla.
            optional={"Responsable legal 2 (ficticio)","DNI de prueba 2"}
            if bool(values["Responsable legal 2 (ficticio)"])!=bool(values["DNI de prueba 2"]):
                raise ValueError("Complete ambos campos del segundo representante o déjelos vacíos.")
        else:
            optional=set()
        if any(not v for k,v in values.items() if k not in optional):
            raise ValueError("Complete los campos requeridos.")
def options(code,key):
    return (ori.choices(code,key) if code in ori.MODELS else ()) or CHOICES.get(key,())

def definitions():
    """Inventario independiente de expedientes. No autoriza cumplimentación."""
    rows=[]
    for code,(title,fields) in MODELS.items():
        meta=metadata(code)
        category=("Evaluación psicopedagógica" if code in psi.MODELS or code==ori.FAM else
                  "Orientación académica" if code in ori.CO else
                  "EOEP" if code.startswith("AUX-EOEP") or code in ori.REFS else "Diversidad")
        rows.append(dict(id=code,name=title,category=category,kind="Guía auxiliar no oficial",
            source=meta["url"],review=meta["estado"]+" · "+meta["curso_fuente"],
            fields=fields,anexo=meta["anexo"],cotejo=meta["cotejo"]))
    return rows

def validate_definition(code,values,review=False):
    """Reglas de formulario recuperadas; no sustituyen contexto académico ni autorización."""
    if code not in MODELS or not isinstance(values,dict) or set(values)!=set(MODELS[code][1]):
        raise ValueError("Campos incompatibles")
    if any(not isinstance(v,str) or len(v)>4000 for v in values.values()):
        raise ValueError("Valor incompatible")
    validate(code,values,review)

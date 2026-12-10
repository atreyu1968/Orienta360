"""Asistentes auxiliares cotejados con anexos públicos 2026-2027.
No reproducen ni sustituyen el documento oficial; no autorizan decisiones ni firmas.
"""
import json
from expediente import clean
from configuracion import COMPETENCIAS,LEVELS
from originales import source
import psicopedagogia_aux as psi
import orientacion_aux as ori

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
def context(db,aid,course,mid,day,code,competency_id=None):
    if code in psi.MODELS:
        raise ValueError("Utilice el contexto psicopedagógico específico.")
    row=db.execute("""SELECT e.etapa,c.inicio,c.fin FROM matriculas m JOIN grupos g ON g.id=m.grupo_id
       JOIN ensenanzas e ON e.id=g.ensenanza_id JOIN cursos_academicos c ON c.id=m.curso_id WHERE m.id=?""",(mid,)).fetchone()
    if not row or (row[1],row[2])!=(2026,2027):
        raise ValueError("Estos asistentes corresponden exclusivamente a los anexos 2026-2027.")
    if code.startswith("AUX-DIV") and row[0]!="ESO":
        raise ValueError("Asistente limitado a ESO.")
    if competency_id is None:
        return {},None
    if code!="AUX-DIV-3B":
        raise ValueError("La valoración solo se reutiliza para el anexo 3B.")
    r=db.execute("""SELECT niveles,fecha FROM competencias_demo
       WHERE id=? AND alumno_id=? AND curso_id=? AND matricula_id=? AND fecha<=?""",(competency_id,aid,course,mid,day)).fetchone()
    if not r:
        raise ValueError("Valoración no compatible con la matrícula y fecha del informe.")
    levels=json.loads(r[0])
    if set(levels)!=set(COMPETENCIAS) or any(v not in LEVELS for v in levels.values()):
        raise ValueError("Valoración incompleta.")
    return levels,{"id":competency_id,"fecha":r[1]}
def sources(db,aid,course):
    return db.execute("SELECT id,fecha FROM competencias_demo WHERE alumno_id=? AND curso_id=? ORDER BY fecha DESC,id DESC",(aid,course)).fetchall()

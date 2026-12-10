"""Guías de orientación y actas auxiliares. Exclusivamente ejemplos ficticios."""
import json
from configuracion import COMPETENCIAS,LEVELS
from originales import source
from psicopedagogia_aux import PROP,DICT,UPDATE,BOC
from expediente import iso
from datetime import datetime
CO2="AUX-CO-2"
CO3="AUX-CO-3"
COF="AUX-CO-FIN"
FAM="AUX-PSI-FAMILIA"
REF="AUX-REF-ESO"
REFP="AUX-REF-PDC"
CO=(CO2,CO3,COF)
REFS=(REF,REFP)
BASE=("Logro de objetivos",*COMPETENCIAS,"Intereses expresados por el alumnado",
      "Itinerario acordado por equipo docente","Observaciones y justificación","Tutor/a (ficticio)","Director/a (ficticio)")
REF_FIELDS=("Materias o ámbitos y referentes curriculares",*("Último nivel adecuado "+k for k in COMPETENCIAS),
            "Evidencias y fecha de reunión","Asistentes y materias (datos ficticios)","Director/a (ficticio)")
MODELS={
 CO2:("Consejo orientador 2.º ESO — ficha auxiliar",BASE),
 CO3:("Consejo orientador 3.º ESO para CFGB — ficha auxiliar",BASE+("Título CFGB propuesto",)),
 COF:("Consejo orientador final de ESO/escolarización — ficha auxiliar",("Finalidad",)+BASE),
 FAM:("Acta de información familiar — ficha auxiliar",("Hora de reunión HH:MM","Asistentes (datos ficticios)","Conclusiones comunicadas","Medidas y propuesta explicadas","Posición familiar expresada","Observaciones o discrepancias","Trámites y firmas pendientes")),
 REF:("Acta de referente curricular ESO — ficha auxiliar IX.C",REF_FIELDS),
 REFP:("Acta de referente curricular PDC — ficha auxiliar IX.D",("Año PDC confirmado",)+REF_FIELDS)
}
CHOICES={"Logro de objetivos":("Alcanzados","No alcanzados","En proceso"),
 "Finalidad":("Final de etapa","Final de escolarización"),
 "Posición familiar expresada":("Conformidad expresada","Discrepancia expresada","Sin opinión recabada"),
 "Año PDC confirmado":("1.º PDC","2.º PDC")}
def choices(code,key):
    if code in REFS and key.startswith("Último nivel adecuado "):
        return (("Sin valorar",)+tuple(f"{n}.º Primaria" for n in range(1,7))+tuple(f"{n}.º ESO" for n in range(1,5))) if code==REF else ("Sin valorar","1.º ESO","2.º ESO","1.º PDC","2.º PDC")
    return CHOICES.get(key,())
def metadata(code):
    return {"anexo":("Orden 31/05/2023, art. 21 y anexos 5-6" if code in CO else "Orden 01/09/2010, art. 32 y anexo III" if code==FAM else "EOEP anexo IX.C" if code==REF else "EOEP anexo IX.D"),
      "url":"https://www.gobiernodecanarias.org/boc/2023/110/001.html" if code in CO else BOC if code==FAM else source("EOEP-IX"),
      "curso_fuente":"2026-2027" if code in REFS else "Referencia normativa; cotejar instrucciones aplicables",
      "cotejo":"2026-12-10","estado":"Ficha auxiliar ficticia, no oficial"}
def validate(code,values,review=False):
    for k,v in values.items():
        opts=choices(code,k)
        if opts and v and v not in opts:
            raise ValueError("Opción no válida: "+k)
    if code==FAM and values["Hora de reunión HH:MM"]:
        hour=values["Hora de reunión HH:MM"]
        if datetime.strptime(hour,"%H:%M").strftime("%H:%M")!=hour:
            raise ValueError("Hora requerida HH:MM.")
    if review and code==CO3 and values["Itinerario acordado por equipo docente"].strip().upper()!="CFGB":
        raise ValueError("Esta ficha solo corresponde a una propuesta CFGB; escriba CFGB como itinerario.")
def context(db,aid,course,mid,day,code,competency_id=None,previous_id=None,reuse_references=False):
    stage,level,year=db.execute("""SELECT e.etapa,g.nivel,c.inicio FROM matriculas m JOIN grupos g ON g.id=m.grupo_id
      JOIN ensenanzas e ON e.id=g.ensenanza_id JOIN cursos_academicos c ON c.id=m.curso_id WHERE m.id=?""",(mid,)).fetchone()
    if code!=FAM and stage!="ESO":
        raise ValueError("Ficha auxiliar limitada a ESO.")
    if code==FAM and stage not in ("ESO","BACH"):
        raise ValueError("Ficha familiar de demostración limitada a ESO/Bachillerato.")
    if code==CO2 and level!=2 or code==CO3 and level!=3:
        raise ValueError("Nivel incompatible con este consejo orientador.")
    if code in REFS and year!=2026:
        raise ValueError("Referencia de anexos IX del curso 2026-2027.")
    values={}
    provenance={}
    if code==CO3:
        values["Itinerario acordado por equipo docente"]="CFGB"
    if competency_id is not None:
        if code not in CO:
            raise ValueError("PA/AD/MA/EX no equivale al último nivel curricular adecuado.")
        row=db.execute("""SELECT niveles,fecha FROM competencias_demo WHERE id=? AND alumno_id=? AND curso_id=? AND matricula_id=? AND fecha<=?""",
                       (competency_id,aid,course,mid,day)).fetchone()
        if not row:
            raise ValueError("Valoración no compatible.")
        levels=json.loads(row[0])
        if set(levels)!=set(COMPETENCIAS) or any(v not in LEVELS for v in levels.values()):
            raise ValueError("Valoración incompleta.")
        values.update(levels)
        provenance["valoracion_origen"]={"id":competency_id,"fecha":row[1]}
    if code==FAM:
        row=db.execute("""SELECT id,fecha,codigo,revision FROM informes_demo WHERE id=? AND alumno_id=? AND fecha<=?
             AND estado='revisado' AND codigo IN (?,?,?)""",(previous_id,aid,day,PROP,DICT,UPDATE)).fetchone()
        if not row:
            raise ValueError("Seleccione un informe psicopedagógico revisado del mismo alumno.")
        provenance["acta_informe"]={"id":row[0],"fecha":row[1],"codigo":row[2],"revision":row[3]}
    elif previous_id is not None:
        raise ValueError("Informe previo solo aplicable al acta familiar.")
    if reuse_references:
        if code not in REFS:
            raise ValueError("Reutilización de referentes solo para IX.C o IX.D.")
        rows=db.execute("""SELECT id,fecha,materia,referente FROM referentes_demo WHERE alumno_id=? AND curso_id=? AND matricula_id=? AND fecha<=? ORDER BY fecha DESC,id DESC""",(aid,course,mid,day)).fetchall()
        chosen={}
        for rid,when,subject,ref in rows:
            chosen.setdefault(subject.casefold(),(rid,when,subject,ref))
        if not chosen:
            raise ValueError("No hay referentes compatibles.")
        text="\n".join(f"{r[2]}: {r[3]} (registro {r[0]}, {r[1]})" for r in chosen.values())
        if len(text)>4000:
            raise ValueError("Referentes demasiado extensos; seleccione y redacte manualmente.")
        values["Materias o ámbitos y referentes curriculares"]=text
        provenance["referentes_origen"]=[r[0] for r in chosen.values()]
    return values,provenance

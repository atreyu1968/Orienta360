# Definiciones de orientacion_aux.py (blob 308e8c4bd23ea8a250ab7bd5e50caf99ea5497b7); se excluye el contexto SQLite.
"""Guías de orientación y actas auxiliares. Exclusivamente ejemplos ficticios."""
from document_models import COMPETENCIAS,LEVELS
from document_models import public_reference as source
from aux_psychology import PROP,DICT,UPDATE,BOC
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

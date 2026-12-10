"""Redacción determinista local: no IA generativa, red, fichero ni telemetría.
Solo organiza observaciones explícitas. Nunca deduce diagnósticos ni decisiones.
"""
from hashlib import sha256
from dataclasses import dataclass
VERSION="1.0"
STYLES=("Narrativo","Esquemático")
# Lista positiva: campos de descripción. Las decisiones, conclusiones diagnósticas,
# consentimientos, firmas, niveles, fechas e identificadores quedan en edición manual.
FIELDS=frozenset((
 "Motivo y objetivo","Motivo","Información relevante","Información educativa relevante","Acuerdos","Seguimiento",
 "Necesidades observadas","Objetivos","Actuaciones y responsables","Indicadores y revisión","Objetivos previos",
 "Actuaciones realizadas","Evolución observada","Propuestas y revisión","Motivo inicial","Resultados",
 "Consulta","Orientaciones metodológicas","Medidas propuestas","Barreras observadas",
 "Medidas de accesibilidad y evaluación","Responsables","Comprobación de resultados de aprendizaje",
 "Necesidades funcionales","Medidas de apoyo y accesibilidad","Coordinación y responsables",
 "Intereses y preferencias expresadas","Objetivos del plan","Alternativas y actuaciones registradas",
 "Motivo y origen de la evaluación","Trayectoria escolar y respuesta a medidas previas",
 "Condiciones personales relevantes para la educación","Competencia y referente curricular",
 "Procesos de aprendizaje y valoración cognitiva","Aspectos socioafectivos","Comunicación y lenguaje",
 "Estilo de aprendizaje","Contexto del aula y del centro","Contexto familiar y social",
 "Orientaciones educativas y seguimiento","Instrumentos y documentos de referencia",
 "Motivo de actualización","Evolución y evidencias desde el informe previo","Apartados modificados",
 "Respuesta educativa y recursos revisados","Intereses expresados por el alumnado",
 "Observaciones y justificación","Observaciones o discrepancias","Materias o ámbitos y referentes curriculares",
 "Evidencias y fecha de reunión","Contexto y necesidades","Acción tutorial",
 "Orientación académica y profesional","Atención a la diversidad","Coordinación y recursos",
 "Temporalización e indicadores","Actuaciones y valoración","Cumplimiento de objetivos","Dificultades",
 "Propuestas para el siguiente periodo","Evaluación del plan anual","Coordinación","Resultados y dificultades",
 "Propuestas de mejora"))
LABELS={"objetivo":"Objetivo registrado","resumen":"Anotación de la actuación",
        "acuerdos":"Acuerdos registrados","seguimiento":"Nota de seguimiento"}
@dataclass(frozen=True)
class Evidence:
    token:str
    date:str
    kind:str
    text:str
    @property
    def label(self):
        return LABELS[self.kind]+" · "+self.date
def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()
def permitted(field):
    return field in FIELDS
def eligible(code,field):
    # No extraer datos de expedientes para campos de decisión/actas/consentimiento.
    return permitted(field) and code not in ("AUX-EOEP-VIII","AUX-DIV-3A","AUX-DIV-3B","AUX-DIV-3C")
def evidence(db,aid,course,day,code,field):
    if not eligible(code,field): return []
    # Reutilización explícita; no se preseleccionan registros. Sin diagnósticos, protocolos,
    # adjuntos, representantes, otras personas o hechos posteriores al informe.
    found=[]
    for i,d,k,goal,summary,agreements in db.execute("""SELECT i.id,i.fecha,i.categoria,d.objetivo,d.resumen,d.acuerdos
       FROM intervenciones i JOIN actuaciones_detalle d ON d.intervencion_id=i.id
       WHERE i.alumno_id=? AND i.curso_id=? AND i.fecha<=? ORDER BY i.fecha DESC,i.id DESC LIMIT 100""",(aid,course,day)):
        for kind,txt in (("objetivo",goal),("resumen",summary),("acuerdos",agreements)):
            if txt and txt.strip(): found.append(Evidence(f"act:{i}:{kind}",d,kind,txt))
    for i,d,txt in db.execute("""SELECT s.id,s.fecha,s.nota FROM seguimientos s JOIN intervenciones i ON i.id=s.intervencion_id
       WHERE i.alumno_id=? AND i.curso_id=? AND s.fecha<=? AND i.fecha<=? ORDER BY s.fecha DESC,s.id DESC LIMIT 100""",(aid,course,day,day)):
        if txt and txt.strip(): found.append(Evidence(f"seg:{i}",d,"seguimiento",txt))
    # Limitar por significado del campo. Los objetivos y acuerdos no son resultados.
    if field in ("Acuerdos",): kinds={"acuerdos"}
    elif field in ("Objetivos","Objetivos previos","Objetivos del plan","Motivo y objetivo","Motivo inicial","Motivo","Motivo de actualización","Motivo y origen de la evaluación","Consulta"): kinds={"objetivo"}
    elif field in ("Seguimiento","Indicadores y revisión","Evolución observada","Evolución y evidencias desde el informe previo","Resultados","Comprobación de resultados de aprendizaje"): kinds={"seguimiento"}
    elif field in ("Actuaciones y responsables","Actuaciones realizadas","Alternativas y actuaciones registradas","Trayectoria escolar y respuesta a medidas previas"): kinds={"resumen","seguimiento"}
    else: kinds=set() # Redacción de notas manuales: no atribuir observaciones a categorías no acreditadas.
    return sorted((e for e in found if e.kind in kinds),key=lambda e:(e.date,e.token),reverse=True)
def compose(field,style,notes,selected=(),limit=4000):
    if not permitted(field) or style not in STYLES:
        raise ValueError("Apartado o estilo no admitido.")
    if not isinstance(notes,str): raise ValueError("Notas no válidas.")
    notes=notes.strip()
    selected=tuple(selected)
    if len(selected)>8 or len({e.token for e in selected})!=len(selected):
        raise ValueError("Seleccione hasta ocho evidencias distintas.")
    if not notes and not selected:
        raise ValueError("Introduzca una nota o seleccione una evidencia. No se inventan contenidos.")
    chunks=[]
    if notes:
        chunks.append(("Anotaciones aportadas por el profesional:\n" if style=="Narrativo" else "Anotaciones:\n")+notes)
    for e in selected:
        heading=e.label
        if style=="Narrativo":
            chunks.append(f"Con fecha {e.date}, figura en el registro la siguiente información ({LABELS[e.kind].lower()}):\n«{e.text.strip()}»")
        else: chunks.append(f"{heading}:\n{e.text.strip()}")
    text="\n\n".join(chunks)
    if len(text)>limit: raise ValueError("El apartado excede el límite. Reduzca las notas o evidencias; no se recortan automáticamente.")
    return text
def draft(db,aid,report,field,style,notes,tokens):
    if report["estado"]!="borrador" or field not in report["contenido"]["campos"] or not eligible(report["codigo"],field):
        raise ValueError("Apartado no disponible para redacción asistida.")
    available={e.token:e for e in evidence(db,aid,report["curso_id"],report["fecha"],report["codigo"],field)}
    if not isinstance(tokens,(tuple,list)) or any(t not in available for t in tokens):
        raise ValueError("Evidencia no disponible para este expediente, apartado y fecha.")
    chosen=[available[t] for t in tokens]
    text=compose(field,style,notes,chosen)
    return text,{"motor":VERSION,"estilo":style,"fuentes":[{"id":e.token,"fecha":e.date,"sha256":fingerprint(e.text)} for e in chosen],
                 "notas_profesional":bool(notes.strip()),"sha256_texto":fingerprint(text)}
def merge_provenance(db,aid,report,values,pending=None):
    """Guarda metadatos solo para textos generados que no hayan sido modificados.
    Verifica nuevamente fuentes y texto dentro de la transacción del informe.
    """
    prior=report["contenido"].get("redaccion_local",{})
    out={k:v for k,v in prior.items() if k in values and isinstance(v,dict) and v.get("sha256_texto")==fingerprint(values[k])}
    for key,spec in (pending or {}).items():
        if key not in values: raise ValueError("Apartado de redacción no válido.")
        if fingerprint(values[key])!=spec["sha256_texto"]:
            out.pop(key,None)
            continue # edición manual posterior: no atribuir al motor un texto distinto.
        text,meta=draft(db,aid,report,key,spec["estilo"],spec["notas"],spec["tokens"])
        if text!=values[key] or meta["fuentes"]!=spec["fuentes"]:
            raise ValueError("Han cambiado las evidencias. Vuelva a generar o edite el apartado manualmente.")
        out[key]=meta
    return out

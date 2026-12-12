"""Metadatos reutilizados de la versión individual; no habilitan documentos oficiales."""
# Fuentes originales: informes.py (62804cf7f83f20752923695e3f1308b6d659d8ad), vocacion.py (bf3923e0abc83706aa55b2f6fdbc6fae135f7b6c), originales.py (a77ab3ae3416d3d5e0f55e62e7dbbcd9c0e6117f).
TEMPLATES={
 "ORI-09":("Informe individual de orientación vocacional",("Intereses y preferencias expresadas","Objetivos del plan","Alternativas y actuaciones registradas","Decisión expresada y próximos pasos")),
 "ORI-04":("Entrevista con el alumnado",("Motivo y objetivo","Información relevante","Acuerdos","Seguimiento")),
 "ORI-05":("Entrevista familiar",("Motivo","Información educativa relevante","Acuerdos","Seguimiento")),
 "ORI-13":("Plan individual de intervención",("Necesidades observadas","Objetivos","Actuaciones y responsables","Indicadores y revisión")),
 "ORI-14":("Informe de seguimiento",("Objetivos previos","Actuaciones realizadas","Evolución observada","Propuestas y revisión")),
 "ORI-15":("Informe de cierre",("Motivo inicial","Actuaciones realizadas","Resultados","Recomendaciones posteriores")),
 "ORI-16":("Asesoramiento al profesorado",("Consulta","Orientaciones metodológicas","Medidas propuestas","Seguimiento")),
 "FP-02":("Adaptación de las condiciones de evaluación",("Barreras observadas","Medidas de accesibilidad y evaluación","Responsables","Comprobación de resultados de aprendizaje")),
 "FP-03":("Apoyo durante la FEOE",("Necesidades funcionales","Medidas de apoyo y accesibilidad","Coordinación y responsables","Seguimiento")),
}

BASE="https://www.gobiernodecanarias.org/cmsgob1/export/sites/educacion/web/_galerias/descargas/otros/"
ORIGINALS={
 "EOEP-V":("Valoración conjunta EOEP","anexo-v-solicitud-valoracion-conjunta-eoep.pdf",14,"Revisión parcial: ficha de identificación; anexos específicos pendientes."),
 "EOEP-VIII":("Consentimiento informado","anexo-viii-consentimiento-informado.pdf",1,"Campos y firmas de representantes; no inferir consentimiento."),
 "EOEP-IX":("Acta de competencia curricular","anexo-ix-acta-nivel-competencial-referente-curricular.pdf",7,"Revisión parcial: matrices por etapa pendientes."),
 "DIV-3A":("Acuerdo PROMECO","anexo_3a.pdf",1,"Identificación, compromisos y firmas de las partes."),
 "DIV-3B":("Idoneidad PDC","anexo_3b.pdf",1,"Competencias clave y propuesta del equipo docente."),
 "DIV-3C":("Acuerdo PDC","anexo_3c.pdf",1,"Identificación, curso del programa, compromisos y firmas.")
}

def public_reference(code):
    return BASE+ORIGINALS[code][1] if code in ORIGINALS else None

# Escalas auxiliares de la versión individual; no constituyen una evaluación oficial.
COMPETENCIAS=("CCL","CP","STEM","CD","CPSAA","CC","CE","CCEC")
LEVELS=("PA","AD","MA","EX")

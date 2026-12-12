# Definiciones de psicopedagogia_aux.py (blob 94d7923d506b8f8f08faa87c094f877a116d8305); se excluye el contexto SQLite.
"""Guías de redacción psicopedagógica de prueba basadas en la Orden de 1-9-2010.
No son informes oficiales, no determinan NEAE, no emiten dictámenes administrativos.
"""
BOC="https://www.gobiernodecanarias.org/boc/2010/181/002.html"
PIP="AUX-PSI-PIP"
PROP="AUX-PSI-PROP"
DICT="AUX-PSI-DICT"
UPDATE="AUX-PSI-ACT"
CORE=("Motivo y origen de la evaluación","Trayectoria escolar y respuesta a medidas previas",
      "Condiciones personales relevantes para la educación","Competencia y referente curricular",
      "Procesos de aprendizaje y valoración cognitiva","Aspectos socioafectivos",
      "Comunicación y lenguaje")
FULL=CORE+("Estilo de aprendizaje","Contexto del aula y del centro","Contexto familiar y social",
      "Conclusiones profesionales y necesidades educativas","Apoyos y recursos propuestos",
      "Adaptaciones por materia, cuando procedan","Orientaciones educativas y seguimiento",
      "Instrumentos y documentos de referencia","Información a responsables legales: acta y fecha de ejemplo",
      "Plazo de revisión previsto")
MODELS={
 PIP:("Preinforme psicopedagógico — borrador auxiliar",CORE+("Conclusiones, orientaciones y propuesta de PEP",)),
 PROP:("Informe psicopedagógico con propuesta — borrador auxiliar",FULL+("Propuesta de orientación psicoeducativa",)),
 DICT:("Informe psicopedagógico con dictamen — borrador auxiliar",FULL+("Propuesta razonada de escolarización","Justificación de apoyos y modalidad","Comprobaciones y visados pendientes")),
 UPDATE:("Actualización psicopedagógica — borrador auxiliar",("Motivo de actualización","Evolución y evidencias desde el informe previo","Apartados modificados","Respuesta educativa y recursos revisados","Cambios en dictamen o propuesta, si proceden","Información a responsables legales","Próxima revisión y trámites pendientes"))
}
def metadata(code):
    return {"anexo":"Orden 01/09/2010 — anexo II" if code==PIP else "Orden 01/09/2010 — anexo III; arts. 28-29 y 32",
            "url":BOC,"curso_fuente":"Referencia normativa 2010; contrastar instrucciones aplicables",
            "cotejo":"2026-12-10","estado":"Guía de redacción ficticia, no oficial"}

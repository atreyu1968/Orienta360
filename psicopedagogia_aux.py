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
def context(db,aid,course,mid,day,code,previous_id):
    stage=db.execute("""SELECT e.etapa FROM matriculas m JOIN grupos g ON g.id=m.grupo_id
        JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.id=?""",(mid,)).fetchone()
    if not stage or stage[0] not in ("ESO","BACH"):
        raise ValueError("Guía de demostración limitada a ESO y Bachillerato.")
    if code!=UPDATE:
        if previous_id is not None:
            raise ValueError("Seleccione informe anterior solo para una actualización.")
        return None
    if previous_id is None:
        raise ValueError("Seleccione un informe psicopedagógico previo revisado de este alumno.")
    row=db.execute("""SELECT id,fecha,codigo,revision,contenido FROM informes_demo
       WHERE id=? AND alumno_id=? AND estado='revisado' AND fecha<=? AND codigo IN (?,?,?)""",
       (previous_id,aid,day,PROP,DICT,UPDATE)).fetchone()
    if not row:
        raise ValueError("Informe previo no compatible.")
    import json
    root=json.loads(row[4]).get("informe_previo",{}).get("inicial_id",row[0])
    return {"id":row[0],"fecha":row[1],"codigo":row[2],"revision":row[3],"inicial_id":root}
def previous_reports(db,aid):
    return db.execute("""SELECT id,fecha,codigo FROM informes_demo WHERE alumno_id=? AND estado='revisado'
       AND codigo IN (?,?,?) ORDER BY fecha DESC,id DESC""",(aid,PROP,DICT,UPDATE)).fetchall()

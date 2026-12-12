# Copia del catálogo público de la versión individual (blob 5335382d19d97461236289c5ade9edefe8242e4c).
"""Inventario local. Referencias verificadas en los índices el 10/12/2026.
No implica validación individual de vigencia ni del contenido de los originales.
"""
EOEP = "https://www.gobiernodecanarias.org/educacion/web/servicios/eoep/instrucciones-de-organizacion-y-funcionamiento/index.html"
DIV = "https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/index.html"
PROT = "https://www.gobiernodecanarias.org/educacion/web/alumnado-familias/protocolos/formularios_intervencion/index.html"
PSI = "https://www.gobiernodecanarias.org/boc/2010/181/002.html"
ESO = "https://www.gobiernodecanarias.org/boc/2023/110/001.html"
NEAE = "https://www.gobiernodecanarias.org/boc/2011/040/005.html"
CATALOG = []
def add(category, kind, url, prefix, items):
    for number, name in items:
        CATALOG.append(dict(id=prefix+"-"+number, category=category, name=name,
                            kind=kind, source=url, review="Pendiente de revisión individual"))
add("EOEP", "Oficial: índice 2026-27", EOEP, "EOEP", [
    ("I","Propuesta de coordinación"),("II","Plan de trabajo de zona"),
    ("III","Acciones pendientes"),("IV","Censo de informes"),
    ("V","Valoración conjunta EOEP"),("VI","Eliminación de dictamen previo"),
    ("VII","Solicitud de evaluación: centros privados y concertados"),
    ("VIII","Consentimiento informado"),("IX","Acta de competencia curricular")])
add("Diversidad", "Oficial: índice 2026-27", DIV, "DIV", [
    ("I","Instrucciones de organización"),("II","Solicitud y autorización"),
    ("3A","Acuerdo PROMECO"),("3B","Idoneidad PDC"),("3C","Acuerdo PDC"),
    ("AD","Adenda documental")])
add("Bienestar y protección","Oficial: índice",PROT,"PROT",[
    ("1","Activación del protocolo"),("1F2","Activación: fase 2"),
    ("2","Escala C-SSRS"),("3A","Guía de comunicación familiar"),
    ("3B","Comunicación familiar"),("3C","Comunicación a Inspección"),
    ("4","Consentimientos"),("5","Derivación sanitaria"),
    ("6","Recomendaciones familiares"),("7","Plan individual de intervención"),
    ("8","Plan individual de postvención"),("9","Postvención tras intento"),
    ("10","Postvención tras fallecimiento"),("11","Comunicación institucional"),
    ("12","Recomendaciones a medios"),("13","Cierre"),
    ("14","Marco normativo"),("15","Actas"),("16","Contactos sanitarios")])
add("Evaluación psicopedagógica","Regulado",PSI,"PSI",[
    ("01","Informe psicopedagógico"),("02","Actualización del informe"),
    ("03","Preinforme psicopedagógico")])
add("Orientación académica","Regulado",ESO,"ESO",[
    ("01","Consejo orientador ESO"),("02","Consejo orientador Grado Básico")])
add("NEAE","Regulado",NEAE,"NEAE",[
    ("01","Adaptación curricular"),("02","Información previa a familias"),
    ("03","Seguimiento de medidas")])
add("Formación Profesional","Propuesta interna","","FP",[
    ("01","Adaptación metodológica"),("02","Adaptación de evaluación"),
    ("03","Apoyo en FEOE"),("04","Accesibilidad del puesto formativo"),
    ("05","Prevención del abandono"),("06","Inserción laboral")])
add("Gestión","Propuesta interna","","ORI",[
    ("01","Solicitud de intervención"),("02","Detección de necesidades"),
    ("03","Ficha individual"),("04","Entrevista alumnado"),("05","Entrevista familia"),
    ("06","Entrevista profesorado"),("07","Observación en aula"),
    ("08","Valoración socioeducativa"),("09","Orientación vocacional"),
    ("10","Orientación profesional"),("11","Prevención del abandono"),
    ("12","Absentismo"),("13","Plan individual"),("14","Seguimiento"),
    ("15","Cierre"),("16","Asesoramiento docente"),("17","Recomendaciones metodológicas"),
    ("18","Adaptación de evaluación"),("19","Necesidades de recursos"),
    ("20","Apoyo FEOE"),("21","Accesibilidad"),("22","Coordinación externa"),
    ("23","Acta equipo docente"),("24","Acta tutoría"),("25","Transición"),
    ("26","Plan anual"),("27","Informe trimestral"),("28","Memoria final"),
    ("29","Evaluación de programas"),("30","Propuestas de mejora")])
def filtered(query="", category="Todas"):
    q=query.casefold().strip()
    return [r for r in CATALOG if (category=="Todas" or category==r["category"])
            and q in " ".join((r["id"],r["name"],r["category"],r["kind"])).casefold()]

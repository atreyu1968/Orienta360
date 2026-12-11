"""Biblioteca local de estructuras de redacción, no evaluaciones ni hechos.
Textos genéricos elaborados con ayuda de IA; revisión profesional pendiente.
No depende de la red, no recibe identificadores ni consulta el almacén.
"""
from dataclasses import dataclass
VERSION="0.31.0"
@dataclass(frozen=True)
class Topic:
    id:str
    category:str
    subject:str
    instruction:str

# Cada entrada es un tema de redacción distinto. Los estilos son variantes de
# estructura, no nuevas observaciones clínicas o pedagógicas.
GROUPS={
 "aprendizaje":(
 ("atención en la tarea","Indique la actividad, el contexto y la conducta observada, sin atribuir causas."),
 ("inicio de tareas","Describa cómo comenzó una tarea concreta y qué ayuda se prestó, si procede."),
 ("mantenimiento del esfuerzo","Indique la duración o condiciones observadas, sin generalizar."),
 ("comprensión de consignas","Describa la consigna, la respuesta y las aclaraciones realizadas."),
 ("planificación de pasos","Anote la secuencia seguida en una actividad concreta."),
 ("uso de estrategias","Identifique la estrategia efectivamente utilizada y su contexto."),
 ("revisión del trabajo","Describa cómo se revisó una actividad o producto."),
 ("transferencia de aprendizajes","Indique las situaciones comparadas y qué se observó en cada una."),
 ("respuesta a apoyos","Describa el apoyo aplicado y la respuesta registrada."),
 ("participación en tareas","Registre una conducta observable, contexto y momento."),
 ("ritmo de trabajo","Indique la tarea y el tiempo registrado, evitando comparaciones no sustentadas."),
 ("organización de materiales","Describa el uso observado de materiales en una situación concreta."),
 ),
 "curricular":(
 ("referente curricular","Identifique el referente que ha determinado el equipo competente."),
 ("actividad evaluada","Indique la actividad y el criterio empleado."),
 ("producción del alumnado","Describa el producto o evidencia examinada."),
 ("competencia comunicativa","Anote una evidencia vinculada al referente, sin asignar niveles."),
 ("competencia matemática","Anote la tarea y la evidencia observada."),
 ("competencia digital","Describa el desempeño constatado en una actividad."),
 ("competencia personal y social","Registre la situación y la evidencia, sin emitir una valoración global."),
 ("competencia ciudadana","Identifique la evidencia curricular correspondiente."),
 ("competencia emprendedora","Describa la tarea y la actuación observada."),
 ("competencia cultural","Identifique el producto o actividad considerada."),
 ("competencia plurilingüe","Indique la actividad lingüística y la evidencia."),
 ("condiciones de evaluación","Describa condiciones y apoyos realmente utilizados."),
 ),
 "comunicacion":(
 ("comprensión oral","Indique el mensaje, contexto y respuesta observada."),
 ("expresión oral","Describa la intervención concreta sin etiquetar al alumnado."),
 ("comprensión lectora","Indique texto, tarea y evidencia de comprensión."),
 ("expresión escrita","Describa características observadas del texto producido."),
 ("interacción conversacional","Anote conductas observables en una conversación."),
 ("petición de aclaraciones","Registre la forma en que se solicitaron aclaraciones, si ocurrió."),
 ("comunicación no verbal","Describa solo conductas pertinentes y observadas."),
 ("uso de apoyos comunicativos","Indique el recurso y el uso registrado."),
 ("comunicación en el aula","Describa la situación y las intervenciones relevantes."),
 ("adaptación del lenguaje","Registre la modificación de consignas y la respuesta constatada."),
 ),
 "autonomia":(
 ("organización de la agenda","Describa el uso registrado de la agenda o instrumento equivalente."),
 ("preparación de materiales","Indique la conducta observada y el contexto."),
 ("gestión del tiempo","Anote la actividad y la planificación efectivamente realizada."),
 ("solicitud de ayuda","Describa cómo se solicitó o recibió ayuda en una situación concreta."),
 ("elección de estrategias","Registre las alternativas consideradas y la elección expresada."),
 ("autorrevisión","Describa una comprobación realizada por el alumnado."),
 ("transición entre tareas","Indique los cambios de actividad y la respuesta observada."),
 ("participación autónoma","Anote qué hizo el alumnado y qué apoyos recibió."),
 ("seguimiento de rutinas","Describa una rutina y su realización registrada."),
 ("responsabilidad sobre tareas","Indique los compromisos y su cumplimiento observado, si consta."),
 ),
 "contexto":(
 ("organización del aula","Describa las condiciones educativas relevantes."),
 ("accesibilidad de materiales","Identifique los recursos y las barreras observadas."),
 ("agrupamientos","Indique la organización realmente aplicada."),
 ("interacción entre iguales","Describa hechos observados, evitando atribuir intenciones."),
 ("participación escolar","Registre la actividad y la participación constatada."),
 ("clima de aula","Anote evidencias concretas, no impresiones globales."),
 ("espacios y desplazamientos","Describa condiciones de acceso pertinentes."),
 ("apoyos disponibles","Identifique únicamente recursos confirmados."),
 ("trayectoria escolar","Indique los datos educativos pertinentes y su procedencia."),
 ("coordinación del equipo docente","Registre acuerdos o actuaciones documentadas."),
 ("situación personal relevante","Limítese a hechos necesarios para la finalidad educativa, con fuente."),
 ("aspectos socioafectivos","Describa conductas observables y contexto, sin diagnóstico."),
 ),
 "familia":(
 ("motivo de entrevista","Indique el motivo comunicado y su procedencia."),
 ("información educativa aportada","Registre lo expresado y atribúyalo a su fuente."),
 ("percepción familiar del aprendizaje","Recoja únicamente manifestaciones expresadas."),
 ("rutinas de estudio comunicadas","Indique información pertinente aportada por la familia."),
 ("recursos de apoyo comunicados","Anote apoyos declarados, sin presumir disponibilidad."),
 ("expectativas expresadas","Recoja lo manifestado, sin inferir preferencias."),
 ("acuerdos de comunicación","Indique los acuerdos efectivamente alcanzados."),
 ("discrepancias manifestadas","Describa posiciones expresadas con lenguaje neutral."),
 ("información pendiente","Indique qué dato falta, sin convertirlo en una conclusión."),
 ("seguimiento acordado","Registre las actuaciones acordadas, sin dar por supuesto el consentimiento."),
 ),
 "orientacion":(
 ("intereses expresados","Recoja los intereses que ha manifestado el alumnado."),
 ("preferencias formativas","Registre opciones expresadas, no asignadas."),
 ("información facilitada","Indique qué información se proporcionó y cuándo."),
 ("alternativas exploradas","Identifique las alternativas realmente examinadas."),
 ("requisitos de acceso","Anote requisitos contrastados y su fuente, sin garantizar admisión."),
 ("expectativas profesionales","Recoja aspiraciones expresadas por el alumnado."),
 ("barreras comunicadas","Describa dificultades manifestadas sin excluir opciones."),
 ("actividades de exploración","Registre actividades realizadas."),
 ("objetivos de orientación","Indique objetivos expresamente acordados."),
 ("próximos pasos","Anote acciones acordadas, sin decidir itinerarios."),
 ("coordinación con tutoría","Describa actuaciones de coordinación documentadas."),
 ("revisión del plan","Indique información registrada durante el seguimiento."),
 ),
 "medidas":(
 ("barreras en el acceso","Describa la barrera observada y su contexto."),
 ("claridad de consignas","Indique una medida seleccionada por el profesional, no una recomendación automática."),
 ("secuenciación de actividades","Especifique la actuación propuesta o realizada y su estado."),
 ("apoyo visual","Identifique el recurso y su finalidad acordada."),
 ("organización de tiempos","Registre la medida expresamente seleccionada."),
 ("accesibilidad de documentos","Indique el ajuste concreto acordado."),
 ("condiciones de evaluación","Describa el ajuste autorizado o propuesto, diferenciando ambos."),
 ("apoyo durante la FEOE","Anote medidas acordadas y responsables, si procede."),
 ("coordinación de apoyos","Identifique la actuación y el responsable confirmado."),
 ("criterios de seguimiento","Registre indicadores elegidos por el profesional."),
 ("evaluación de la medida","Indique las evidencias recogidas, sin asumir eficacia."),
 ("recursos pendientes","Identifique recursos cuya disponibilidad está pendiente de confirmar."),
 ),
 "seguimiento":(
 ("fecha y contexto de revisión","Indique cuándo y en qué contexto se realizó la revisión."),
 ("objetivo objeto de seguimiento","Identifique el objetivo que figuraba en el plan."),
 ("actuación documentada","Registre qué actuación se llevó a cabo."),
 ("evidencias de evolución","Describa los hechos observados y su fuente."),
 ("comparación con registros previos","Indique registros comparados y diferencias constatadas."),
 ("dificultades observadas","Describa obstáculos concretos sin atribuir causas."),
 ("resultado registrado","Indique el resultado comprobado y el instrumento utilizado."),
 ("acuerdos de continuidad","Recoja acuerdos adoptados, no predicciones."),
 ("aspectos pendientes de valorar","Identifique lo que todavía no se ha comprobado."),
 ("revisión prevista","Indique la fecha o condición acordada, si consta."),
 ("modificaciones documentadas","Registre los cambios confirmados en el plan."),
 ("cierre de actuación","Describa el motivo y las actuaciones de cierre registradas."),
 ),
 "coordinacion":(
 ("motivo de coordinación","Registre la finalidad de la actuación."),
 ("interlocutores y funciones","Indique roles profesionales pertinentes, sin nombres innecesarios."),
 ("información compartida","Describa únicamente la información necesaria y autorizada."),
 ("acuerdos adoptados","Indique el acuerdo que consta en el registro."),
 ("responsabilidades asignadas","Registre responsabilidades confirmadas."),
 ("recursos identificados","Anote recursos efectivamente identificados."),
 ("actuaciones previstas","Distinga planificación de ejecución."),
 ("actividades tutoriales","Indique actividades programadas o realizadas, según corresponda."),
 ("coordinación externa","Registre actuación, finalidad y resultado documentado."),
 ("seguimiento de acuerdos","Describa la revisión efectivamente realizada."),
 ),
 "institucional":(
 ("necesidades del centro","Indique necesidades acreditadas y fuente, sin datos individuales."),
 ("objetivos del plan","Registre objetivos aprobados o propuestos, distinguiéndolos."),
 ("actividades planificadas","Indique actividades, destinatarios colectivos y temporalización."),
 ("actividades realizadas","Describa actividades realmente realizadas."),
 ("indicadores del periodo","Indique valores comprobados localmente y su denominador."),
 ("evaluación de objetivos","Describa evidencias y límites de la valoración."),
 ("recursos disponibles","Registre recursos confirmados y limitaciones."),
 ("coordinación institucional","Identifique las actuaciones documentadas."),
 ("dificultades de ejecución","Describa incidencias y efectos constatados."),
 ("propuestas de mejora","Indique propuestas del profesional, no conclusiones automáticas."),
 ("resultados agregados","Registre indicadores agregados sin identificar personas."),
 ("prioridades del próximo periodo","Indique prioridades expresamente establecidas."),
 ),
 "registro":(
 ("motivo documentado","Indique el motivo y quién lo comunicó."),
 ("objetivo registrado","Recoja el objetivo sin modificar su sentido."),
 ("fuente de información","Identifique el tipo de fuente y la fecha pertinente."),
 ("observación directa","Describa un hecho observable y su contexto."),
 ("información comunicada","Recoja información atribuida a quien la aportó."),
 ("instrumentos empleados","Identifique instrumentos realmente utilizados."),
 ("actuación efectuada","Registre la actuación y su estado."),
 ("acuerdo registrado","Recoja el acuerdo efectivamente adoptado."),
 ("información no disponible","Especifique qué información no consta, si corresponde."),
 ("limitaciones de la información","Describa los límites de las evidencias disponibles."),
 ("aspecto actualizado","Identifique el apartado y el cambio documentado."),
 ("documentos consultados","Indique documentos revisados y fecha o versión."),
 )}
# Las etiquetas de campo son deliberadamente exactas y no inferidas.
FIELD_GROUPS={
 "aprendizaje":("Procesos de aprendizaje y valoración cognitiva","Estilo de aprendizaje"),
 "curricular":("Competencia y referente curricular","Materias o ámbitos y referentes curriculares","Comprobación de resultados de aprendizaje"),
 "comunicacion":("Comunicación y lenguaje",),
 "autonomia":("Necesidades funcionales","Necesidades observadas"),
 "contexto":("Condiciones personales relevantes para la educación","Aspectos socioafectivos","Contexto del aula y del centro","Trayectoria escolar y respuesta a medidas previas"),
 "familia":("Información educativa relevante","Contexto familiar y social","Observaciones o discrepancias"),
 "orientacion":("Intereses y preferencias expresadas","Intereses expresados por el alumnado","Objetivos del plan","Alternativas y actuaciones registradas","Orientación académica y profesional"),
 "medidas":("Barreras observadas","Orientaciones metodológicas","Medidas propuestas","Medidas de accesibilidad y evaluación","Medidas de apoyo y accesibilidad","Orientaciones educativas y seguimiento","Respuesta educativa y recursos revisados","Atención a la diversidad","Propuestas y revisión"),
 "seguimiento":("Seguimiento","Indicadores y revisión","Objetivos previos","Evolución observada","Resultados","Evolución y evidencias desde el informe previo","Apartados modificados","Cumplimiento de objetivos","Resultados y dificultades"),
 "coordinacion":("Acuerdos","Actuaciones y responsables","Responsables","Coordinación y responsables","Acción tutorial","Coordinación y recursos","Coordinación"),
 "institucional":("Contexto y necesidades","Temporalización e indicadores","Actuaciones y valoración","Dificultades","Propuestas para el siguiente periodo","Evaluación del plan anual","Propuestas de mejora"),
 "registro":("Motivo y objetivo","Motivo","Información relevante","Objetivos","Actuaciones realizadas","Motivo inicial","Consulta","Motivo y origen de la evaluación","Instrumentos y documentos de referencia","Motivo de actualización","Observaciones y justificación","Evidencias y fecha de reunión")
}
FIELD_INDEX={field:group for group,fields in FIELD_GROUPS.items() for field in fields}
TOPICS=tuple(Topic(f"{group}-{i:02}",group,subject,instruction)
    for group,items in GROUPS.items() for i,(subject,instruction) in enumerate(items,1))
INDEX={t.id:t for t in TOPICS}
VARIANTS=("Narrativo","Registro descriptivo","Esquemático")
def topics(field,query=""):
    group=FIELD_INDEX.get(field)
    q=query.strip().casefold()
    return tuple(t for t in TOPICS if t.category==group and q in (t.subject+" "+t.instruction).casefold())
def fill(field,topic_id,variant,value):
    t=INDEX.get(topic_id)
    if t is None or t.category!=FIELD_INDEX.get(field) or variant not in VARIANTS:
        raise ValueError("Expresión incompatible con este apartado.")
    if not isinstance(value,str) or not value.strip() or len(value.strip())>3000:
        raise ValueError("Introduzca una anotación constatada de 1 a 3000 caracteres.")
    v=value.strip()
    if any(ord(ch)<32 and ch not in "\n\t" for ch in v): raise ValueError("Caracteres de control no permitidos.")
    if variant=="Narrativo": return f"En relación con {t.subject}, se deja constancia de lo siguiente:\n{v}"
    if variant=="Registro descriptivo": return f"Información registrada sobre {t.subject}:\n{v}"
    return f"{t.subject.capitalize()}:\n{v}"
def counts():
    return {k:len(v) for k,v in GROUPS.items()}

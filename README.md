# Orienta360 — Escritorio
Gestión integral de la orientación educativa para IES de Canarias.

## Estado: 0.37 — tres anexos visuales DEMO
Aplicación de escritorio, Windows 10/11 como plataforma inicial. Sin servidor web, sin nube, sin telemetría ni cuentas externas. No apta todavía para expedientes reales. El repositorio es público: nunca publicar datos de alumnado, informes cumplimentados, bases de datos, secretos o copias.

## Ejecutar la demostración
Con Python 3 y Tk instalado:
```
python orienta360.py
```
El catálogo funciona sin conexión; los enlaces oficiales solo se abren al pulsarlos. La pestaña académica utiliza exclusivamente datos sintéticos. El modo predeterminado es temporal, en memoria; el lanzador demo_cifrada.py ofrece una sesión persistente SQLCipher independiente. La interfaz incorpora 78 referencias: 34 entradas de índices oficiales, 8 documentos regulados y 36 propuestas internas. No son 78 originales descargados.

## Arquitectura objetivo
- Interfaz nativa de escritorio (Python/Tk para la demostración; tecnología definitiva sujeta a evaluación de accesibilidad y mantenimiento).
- Base local SQLite con cifrado integral mediante SQLCipher u otra alternativa auditada; cifrado del equipo mediante BitLocker cuando esté disponible. SQLite estándar no cifra la información.
- Claves protegidas mediante mecanismos del sistema operativo y recuperación institucional controlada. Sin claves embebidas.
- Inicio de sesión local vinculado a cuentas individuales autorizadas, bloqueo automático, permisos efectivos, auditoría de acceso y modificación.
- Documentos adjuntos y copias cifrados, restauración probada. Exportaciones PDF/DOCX/ODT explícitas y bajo control del profesional.
- Instalador Windows firmado y actualizaciones verificadas, manuales, posibilidad de uso sin red.
- Sin IA externa, sincronización, servidor HTTP, CDN ni transmisión automática de datos. Consulta de normativa pública opcional sin datos personales.
- No guardar información en carpetas sincronizadas ni generar expedientes reales en la demostración.

## Biblioteca documental de partida
- [EOEP: instrucciones y anexos](https://www.gobiernodecanarias.org/educacion/web/servicios/eoep/instrucciones-de-organizacion-y-funcionamiento/)
- [Atención a la diversidad](https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/)
- [Orden de 1 de septiembre de 2010](https://www.gobiernodecanarias.org/boc/2010/181/002.html)
- [Orden de 31 de mayo de 2023](https://www.gobiernodecanarias.org/boc/2023/110/001.html)
- [Formularios de intervención](https://www.gobiernodecanarias.org/educacion/web/alumnado-familias/protocolos/formularios_intervencion/index.html)

El catálogo es provisional y enlaza las fuentes: todavía no incorpora copias descargadas ni verifica individualmente la vigencia de cada original.

## Módulos previstos
Expedientes, solicitudes, entrevistas, agenda, informes psicopedagógicos, atención a la diversidad, orientación académica y profesional, convivencia, Formación Profesional y FEOE, seguimiento, plan anual y memoria. Formularios integrados con borradores y validación profesional. Separación de informe reservado y orientaciones para docentes.

## Requisitos para producción
El escritorio reduce exposición, pero no garantiza por sí solo el cumplimiento del RGPD/LOPDGDD. Requiere autorización del responsable del tratamiento, consulta al DPD, evaluación de riesgos y, si procede, EIPD; aplicación de las políticas de seguridad y conservación institucionales. Revisar aplicabilidad del ENS. No sustituir procedimientos oficiales o aplicaciones corporativas. Pruebas con datos ficticios; no introducir datos reales hasta la validación institucional, técnica y profesional.

## Hoja de ruta
1. Biblioteca documental local y verificación de originales.
2. Prototipos de formularios con datos ficticios.
3. Almacenamiento cifrado, autenticación, permisos y auditoría.
4. Generación de informes PDF/DOCX y seguimiento.
5. Instalador, actualizaciones, pruebas y piloto autorizado.

## Fase 0.2: descarga y pruebas

Con Python 3.13 de 64 bits, desde la carpeta del proyecto:
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe orienta360.py
```
La instalación de dependencias requiere Internet o un repositorio local autorizado; la interfaz y las pruebas funcionan sin conexión después. El motor SQLCipher no dispone de alternativa en claro. El banco de pruebas crea y elimina una base temporal con datos sintéticos, comprueba recuperación, integridad, rechazo de clave incorrecta y de SQLite ordinario. La autenticación, gestión de claves, almacenamiento de expedientes y permisos todavía no se han implementado.

Descarga opcional de documentos públicos:
```powershell
.\.venv\Scripts\python.exe descargar_originales.py --destino "$env:LOCALAPPDATA\Orienta360\originales" --confirmar
```
El descargador detecta enlaces a formatos compatibles en los tres índices oficiales, limita el origen y tamaño, verifica firmas básicas y genera un manifiesto con URL, fecha y SHA-256. No ejecuta archivos ni modifica los originales; no equivale a validación de contenido, revisión de macros, antivirus o vigencia. Los enlaces no compatibles requieren descarga manual. Los originales descargados no se muestran todavía dentro de la interfaz ni se han incorporado al repositorio. No utilizar expedientes reales.

Pruebas automatizadas previstas en GitHub Actions (Windows y Ubuntu); consultar resultados antes de considerar la versión validada. Instalador EXE pendiente.


## Fase 0.3: cursos académicos y CIAL
Se incorpora `schema.sql` como modelo relacional inicial y `test_academic.py` como pruebas sintéticas en memoria. Una instalación corresponde a un centro. Las enseñanzas, niveles, programas, modalidades, turnos y grupos son configurables.
- CIAL: identificador oficial único, diez caracteres (A00A00000A); se conserva como texto. Puede quedar nulo provisionalmente, sin inventar códigos. La clave interna es estable incluso ante una rectificación verificada.
- Los cursos académicos se gestionan por año de inicio y fin; solo uno puede estar activo. El cierre y la apertura automatizados quedan pendientes.
- El historial de matrículas conserva cambios de grupo, promoción, repetición y cambios de enseñanza. Las intervenciones se vinculan al alumno y al año, y opcionalmente a la matrícula correspondiente.
- El esquema impide CIAL duplicados, formatos incompatibles y referencias cruzadas incoherentes. La comprobación de formato no verifica que un CIAL exista en el directorio oficial.
- Fuente: [Preguntas frecuentes del Directorio del Alumnado (Alisios)](https://www.gobiernodecanarias.org/educacion/Alisios/alisiosweb/code/faq/ListadoPreguntas.aspx?ap=1&id=126&idSub=0).
- Pendiente: interfaz de cursos y grupos, importación local CSV con vista previa y detección de discrepancias por CIAL, gestión de periodos de matrícula, autorización, auditoría de rectificaciones, migraciones y conexión persistente SQLCipher. No se conecta a Pincel Ekade ni al directorio oficial.
- Pruebas: `python -m unittest -v test_academic`. Usan SQLite en memoria sin información real; no prueban el cifrado. No se ha habilitado almacenamiento de expedientes en la interfaz.


## Fase 0.4: interfaz académica de demostración
Ejecutar `python orienta360.py` desde la carpeta del proyecto. La pestaña Cursos y alumnado ofrece cinco grupos sintéticos en dos cursos académicos, selección de grupo, listado de matrículas, historial y previsualización CSV.
- Importación por grupo, con fecha de alta de prueba fijada al 10 de septiembre del curso seleccionado.
- Cabecera requerida: `cial;nombre;apellidos` (UTF-8, separador coma o punto y coma).
- Pulsar «Probar CSV de ejemplo» para no usar archivos reales.
- Solo se aceptan registros sintéticos con CIAL de ejemplo que empieza por Z00Z, nombre que empieza por FICTICIO y apellidos PRUEBA. Esto no es un mecanismo de anonimización; no transformar ni usar datos reales.
- Altas nuevas, nueva matrícula en otro año y detección de matrículas existentes. Duplicados, discrepancias y matrículas activas en otro grupo bloquean el lote. No se efectúan bajas o traslados automáticamente.
- Confirmación explícita, revalidación y transacción atómica; no se guarda ningún dato tras salir.
- `python -m unittest -v test_import test_academic` ejecuta las pruebas del modelo y del importador. No son pruebas de cifrado ni de interfaz gráfica.
- Pendiente: edición de cursos y grupos, asistente de apertura, fecha de alta configurable, traslados explícitos, almacenamiento persistente SQLCipher, autorización, auditoría, permisos, validación y empaquetado. No se admite todavía un CSV de Pincel Ekade real.


## Fase 0.5: administración académica
Desde Cursos y alumnado:
- Nuevo curso: crear un año planificado, opcionalmente copiando solo la estructura de grupos de otro año. No copia matrículas ni expedientes.
- Activar curso: confirmación expresa; cierra el anterior administrativamente, sin borrar ni modificar sus matrículas. No permite reabrir cursos cerrados ni retroceder.
- Enseñanza: dar de alta ESO, Bachillerato, FP Básica, Media, Superior u otra enseñanza con código y denominación propios.
- Nuevo grupo y Editar grupo: nivel, turno, programa, modalidad. No se permite editar grupos con historial; crear otro grupo y trasladar las matrículas.
- Trasladar: seleccionar alumno, destino en el mismo curso y fecha efectiva posterior a la fecha de alta. Cierra la matrícula anterior el día previo y crea otra en una transacción. Los informes mantienen su vínculo original. No modifica automáticamente otras matrículas.
- Importación: fecha de alta configurable, con valor inicial de prueba el 10 de septiembre.
- Todos los cambios son temporales y solo para datos ficticios. El cierre administrativo no equivale a baja individual.
- Pruebas: `python -m unittest -v test_admin test_academic test_import`. No se ha certificado aún su ejecución en Windows.
Pendientes: persistencia cifrada, autenticación, permisos, auditoría, edición de enseñanzas y reapertura autorizada, cierre de matrículas, control de intervalos de matrícula históricos y validación de interfaz. No usar datos reales.


## Fase 0.6: almacenamiento persistente cifrado de demostración
Requiere las dependencias de requirements.txt. No se utiliza SQLite ordinario como alternativa para persistencia.

Desde PowerShell, con el entorno virtual instalado:
```powershell
.\.venv\Scripts\python.exe demo_cifrada.py crear
.\.venv\Scripts\python.exe demo_cifrada.py abrir
```
El lanzador solicita una frase de paso de al menos 16 caracteres por consola sin eco, con confirmación al crear. La ubicación predeterminada es LOCALAPPDATA\Orienta360\demo\orienta-demo.db (en Linux, ~/.local/share/Orienta360/demo). No guardar en carpetas sincronizadas. No introducir información real. La interfaz mantiene las funciones académicas de la demostración, pero en modo cifrado conserva los cambios al salir.

El cierre por inactividad está fijado a 300 segundos. La sesión termina y se debe ejecutar abrir de nuevo; no es una pantalla de desbloqueo. Existe un botón de cierre manual. El registro cifrado audit_demo recoge altas, modificaciones, eliminaciones y apertura/cierre de sesión. Es un registro técnico de prueba, sin identidad individual verificada, sin auditoría de lecturas ni garantía de inmutabilidad. No es un control de acceso multiusuario.

## Copias cifradas y restauración de prueba
Cerrar la aplicación antes de copiar:
```powershell
.\.venv\Scripts\python.exe demo_cifrada.py copia --destino "D:\Orienta360\copia-demo.db"
.\.venv\Scripts\python.exe demo_cifrada.py restaurar --archivo "D:\Orienta360\copia-demo.db" --destino "$env:LOCALAPPDATA\Orienta360\demo\restaurada.db"
.\.venv\Scripts\python.exe demo_cifrada.py abrir --archivo "$env:LOCALAPPDATA\Orienta360\demo\restaurada.db"
```
D: es un ejemplo: adaptar a un soporte local autorizado. Se verifica la clave, versión del esquema, integridad SQL y referencias; se copia el archivo cifrado cerrado sin sobrescribir destinos y se conserva la misma frase de paso. No hay copias automáticas. Un archivo .lock evita sesiones simultáneas cooperativas; tras un cierre anómalo puede quedar un bloqueo residual. Solo eliminarlo manualmente después de verificar que no queda ningún proceso de Orienta360. No es un mecanismo de permisos del sistema operativo.

## Pruebas y restricciones
`python -m unittest -v test_secure` cubre persistencia, rechazo de clave, registro de modificaciones, copia/restauración, exclusión de sesiones y prevención de sobrescritura. Resultados de Windows y del bloqueo gráfico pendientes de confirmar. La frase de paso protege la apertura de la base, pero no identifica usuarios individuales. No existe aún recuperación de credenciales, gestión institucional de claves, política de permisos por perfil, cifrado de adjuntos, auditoría de lecturas, instalador firmado ni aprobación para tratar datos reales. El catálogo oficial continúa pendiente de descarga y revisión individual.


## Fase 0.7: expediente individual
Desde Cursos y alumnado, seleccionar un alumno y pulsar «Expediente individual», hacer doble clic en una fila o abrir el expediente sin selección para usar el buscador global por CIAL o nombre.
- Historial de matrículas de todos los años.
- Actuaciones filtrables por curso, tipo registrado, fecha, estado, objetivo y próxima revisión.
- Alta de entrevistas de alumnado, familias y profesorado, valoraciones, asesoramiento, medidas educativas, orientación académica/profesional, apoyo FEOE y seguimiento.
- Campos de objetivo, resumen, acuerdos y fecha opcional de revisión. Nueva actuación vinculada a la única matrícula válida en la fecha del curso activo.
- Seguimientos cronológicos y cierre explícito. No se permite añadir seguimientos a actuaciones cerradas ni a cursos cerrados. No se borran registros.
- La ficha no es un informe psicopedagógico oficial. Los campos libres son solo para ejemplos ficticios. Aún no dispone de familiares/contactos, documentos adjuntos, edición de actuaciones, agenda integrada, solicitudes ni exportación.
- Los datos de las nuevas tablas se cifran y auditan en el modo persistente; en el modo temporal se pierden al salir. No existe aún autorización individual ni auditoría de lecturas.

## Actualización del almacén de demostración
Antes de abrir una base creada con la 0.6, realizar una copia cifrada con el comando copia. La versión 0.7 migra automáticamente el esquema interno 1 a 2 al abrir en una transacción, sin eliminar los datos existentes. Las operaciones de copia/restauración no migran el archivo de origen. Se conserva la compatibilidad de lectura para copiar el esquema 1. No se admite volver a abrir un almacén migrado con versiones antiguas; conservar la copia previa. Migración publicada pero pendiente de validación efectiva en Windows.
Pruebas: `python -m unittest -v test_expediente` (incluye una prueba de migración que simula la estructura anterior con datos ficticios). No usar expedientes reales.


## Fase 0.8: tramitación de solicitudes
Abrir el expediente individual y seleccionar la pestaña Solicitudes. Registrar una solicitud ficticia con curso activo, fecha, origen, motivo y prioridad seleccionada manualmente. El flujo es recibida → en revisión → en intervención → cerrada. Es posible archivar antes de iniciar la intervención, con una nota justificativa. Para iniciar intervención se debe crear previamente una actuación abierta del mismo alumno y curso en la pestaña Actuaciones, y seleccionarla al tramitar. El cierre requiere que la actuación vinculada esté cerrada. Se mantiene la matrícula original y el historial de estados y notas. No existe todavía bandeja global de solicitudes ni recepción electrónica por parte de profesores. La prioridad no constituye valoración clínica ni decisión automática.

La pestaña Representantes admite exclusivamente nombres ficticios, vínculo y estado de acreditación de ejemplo. No verifica jurídicamente la representación ni incorpora teléfonos, direcciones o documentos de identidad.

La pestaña Adjuntos de prueba genera un documento de texto fijo en memoria, asociado al alumno y curso, con tamaño y SHA-256. Se almacena como BLOB dentro del almacén SQLCipher en modo persistente; la lectura verifica la huella y muestra el texto dentro de la aplicación sin crear un archivo en claro. No permite importar ni exportar documentos reales. La huella comprueba integridad básica, no autenticidad documental. El modo temporal no persiste.

## Migración 0.8
Realizar copia cifrada antes de abrir un almacén anterior. El esquema interno 3 amplía las versiones 1 y 2 mediante una transacción, conserva las tablas existentes e incorpora auditoría de las nuevas tablas. El comando de copia no migra el origen. No abrir el esquema 3 con versiones anteriores.

Pruebas: `python -m unittest -v test_solicitudes test_expediente`. Se han añadido nueve pruebas de solicitudes, trazabilidad, representantes y adjuntos. Su ejecución y las pruebas de cifrado y de interfaz siguen pendientes de verificación. Pendiente asimismo la autenticación individual, permisos, auditoría de lecturas, importación controlada de adjuntos, bandeja global, originales oficiales y generador documental. No introducir datos reales.


## Fase 0.9: generador de informes internos
En Expediente individual → Informes internos:
- Ocho modelos internos: entrevista con el alumnado, entrevista familiar, plan individual, seguimiento, cierre, asesoramiento docente, adaptación de evaluación y apoyo FEOE.
- Autocompletado de identidad, CIAL, curso académico y datos de matrícula al crear un informe. Se conserva esa instantánea aunque cambie la matrícula.
- Campos específicos por modelo, guardado de borradores, comprobación de campos antes de revisar y bloqueo de edición tras marcar como revisado. La revisión de demostración no equivale a firma oficial o validación profesional.
- Vista previa de texto, exportación expresa de informes revisados en PDF, DOCX (Word) y ODT (LibreOffice Writer). Los archivos ODT se generan directamente como paquetes OpenDocument 1.2 con la biblioteca estándar de Python; no requieren instalar LibreOffice para generarlos.
- Todos los documentos incluyen rótulos de demostración y modelo interno no oficial. No se habilita generación de sustitutos de plantillas oficiales pendientes de verificar.
- Las exportaciones se generan en memoria y se guardan en la ruta elegida por el usuario, sin sobrescribir archivos existentes. Son archivos **sin cifrar**, a diferencia del registro en SQLCipher. No utilizar expedientes reales ni carpetas sincronizadas.
- Actualizar las dependencias con `python -m pip install -r requirements.txt` en el entorno virtual. ReportLab y python-docx se usan para PDF y DOCX respectivamente.
- Esquema interno 4: migración transaccional desde versiones 1, 2 y 3. Realizar una copia cifrada antes de abrir almacenes anteriores. El registro de informes se incorpora a la auditoría técnica existente.
- Pruebas: `python -m unittest -v test_informes test_expediente`. Se han programado nueve pruebas de informes, incluida estructura ODT, codificación, marcado de demostración y formato PDF/Word. Ejecución completa y apertura visual en Windows/LibreOffice pendientes de verificar.

## Pendientes
Descargar y revisar los originales oficiales y su vigencia, mapear campos y firmas, respetar formatos exigidos por la Consejería, ampliar modelos internos, crear historial completo de versiones y auditoría de exportaciones, automatizar reutilización de datos de actuaciones, completar permisos y autenticación individual, agenda y memoria anual, instalador y validación de seguridad. No utilizar datos reales.


## Fase 0.10
Pestaña Originales oficiales: seis enlaces directos comprobados el 10/12/2026, correspondientes a EOEP V, VIII, IX y Diversidad 3A, 3B y 3C del curso 2026-2027. Descarga individual voluntaria; almacenamiento en LOCALAPPDATA\Orienta360\originales-publicos (Linux: ~/.local/share/Orienta360/originales-publicos). Se conservan versiones por SHA-256, URL y fecha, sin modificar los PDF originales. Abrir copia local consulta la versión más reciente cuya huella coincide; usa el visor del sistema. La descarga es síncrona y puede bloquear temporalmente la interfaz. La huella no certifica firma electrónica, autenticidad jurídica o vigencia. No hay descarga automática ni se han incluido los PDF binarios en GitHub. Revisar los originales y su ámbito antes de convertirlos; el anexo V y IX requieren revisar las páginas restantes. No copiar los códigos de verificación o firmas de la resolución en documentos nuevos ni presumir consentimiento o idoneidad.

En Expediente → Informes internos → Desde actuación, seleccionar una entrevista de alumnado o familia o asesoramiento docente del curso activo. Se reutilizan objetivo, resumen, acuerdos y fecha de revisión como borrador editable, con identificación de actuación de origen. No se incluyen automáticamente notas de seguimiento ni se emiten conclusiones. Se mantienen los tres formatos PDF, DOCX y ODT, con la advertencia de exportación en claro.
No cambia el esquema 4. Pruebas nuevas: `python -m unittest -v test_originales` (red simulada, no prueba descarga real). Sigue pendiente validar la ejecución completa, reproducir fielmente formularios oficiales, completar autenticación, permisos, agenda, memoria e instalador. Solo datos ficticios.


## Fase 0.11: configuración institucional y valoración auxiliar
- Pestaña Configuración: denominación del centro, código de prueba, municipio, EOEP y profesional de referencia. Se comparte el mismo almacén de demostración que la gestión académica. Solo nombres/códigos ficticios (IES FICTICIO, DEMO-000, EOEP FICTICIO, FICTICIO PROFESIONAL); no son credenciales de acceso ni códigos oficiales.
- Los nuevos informes guardan una instantánea del centro y profesional de referencia. Los PDF, DOCX y ODT muestran la denominación, código y profesional sin firma, manteniendo el rótulo de demostración. Los informes antiguos siguen siendo legibles.
- Expediente → Identificación: primer y segundo apellido, fecha de nacimiento opcional, edad calculada a la fecha de consulta. La separación de apellidos debe coincidir con el dato ya registrado; no modifica el CIAL.
- Expediente → Competencias ESO: registro manual de las ocho competencias CCL, CP, STEM, CD, CPSAA, CC, CE, CCEC. Valores auxiliares PA/AD/MA/EX, sin puntuación, sin decisión automatizada, con observación opcional. Se conservan las valoraciones fechadas. Esta escala es de demostración, pendiente de cotejo definitivo con el anexo oficial. No utilizarla para evaluar RA/CE de FP.
- Expediente → Referentes ESO: materia, referente curricular y evidencia educativa ficticia, vinculados a matrícula, fecha y curso activo. Conserva el historial. No genera actas oficiales ni verifica automáticamente el currículo.
- El esquema interno 5 añade cuatro tablas y sus disparadores de auditoría. Migra desde esquemas 1 a 4 al abrir; realizar previamente una copia cifrada. No se modifican los originales oficiales.
- Ocho pruebas nuevas: `python -m unittest -v test_configuracion`. No se ha confirmado ejecución ni interfaz Windows. Pendientes: logotipo, código real de centro, identificación y permisos profesionales, formularios oficiales tras verificar íntegramente los originales, agenda, plan anual/memoria e instalador.


## Fase 0.12: atención a la diversidad y medidas educativas
En Expediente individual → Medidas educativas:
- Registro auxiliar de barreras observadas, objetivos, acciones, responsable, referencia curricular/contexto FEOE y fecha prevista de revisión. No acredita NEAE ni sustituye una evaluación psicopedagógica, PEP, adaptación curricular, acta o autorización oficial.
- Tipos generales: apoyo educativo, necesidades de apoyo observadas, accesibilidad y coordinación educativa.
- Tipos auxiliares de ESO: propuesta de adaptación curricular, PEP, PDC y PROMECO. La selección de un tipo no prueba la elegibilidad ni la aprobación del programa; el alcance de esta demostración está limitado a ESO para esos tipos.
- Tipos de FP: adaptación metodológica, condiciones de evaluación y apoyo FEOE. Se exige una referencia de texto al módulo/RA/CE o contexto formativo; aún no existe catálogo curricular ni validación de RA/CE. No altera los resultados de aprendizaje o criterios de evaluación ni autoriza su modificación.
- Estado inicial propuesta; paso manual a en aplicación o descartada. Durante aplicación se registra seguimiento con resultado, evidencia y próxima revisión; se puede finalizar con justificación. No se permite añadir revisiones tras finalizar o descartar. La puesta en aplicación aquí es solo un estado de demostración, no una autorización.
- Filtro por estado, historial de revisiones, asociación a matrícula y curso, y consulta programática de revisiones vencidas o próximas. Todavía no hay agenda global, aviso automático, traslado de medidas entre años, edición de acciones ni generación de informes desde medidas.
- Esquema interno 6: dos tablas nuevas y registro técnico de cambios. Migración desde versiones 1–5; copia cifrada previa obligatoriamente recomendada. Los registros antiguos se conservan según el diseño de la migración.
- Once pruebas nuevas: `python -m unittest -v test_diversidad`. Ejecución integral y pruebas gráficas pendientes de verificar. Exclusivamente datos ficticios.

Siguientes prioridades: bandeja de trabajo y agenda, continuidad de medidas entre cursos, informes de apoyo desde registros, originales oficiales cumplimentables tras validación, memoria anual, autenticación individual, permisos, auditoría de accesos y exportaciones, instalador y pruebas de seguridad. 


## Fase 0.13: inicio, agenda y bandeja de pendientes
- Inicio y agenda: selector de curso, contadores calculados de solicitudes pendientes, informes en borrador, intervenciones abiertas, medidas activas, citas pendientes y revisiones vencidas.
- Agenda y revisiones: fechas de intervención y medida consultadas directamente desde sus tablas, sin duplicar registros. Filtros hasta hoy (incluye vencidos), 7 días, 30 días o todo; opción de incluir citas manuales cerradas. Las revisiones se actualizan desde el expediente, no desde la agenda. Al añadir un seguimiento de actuación, se puede mantener, reprogramar o retirar su próxima revisión explícitamente.
- Bandeja de pendientes: solicitudes abiertas, informes borrador e intervenciones abiertas; acceso directo a la ficha del alumno. Actualizar para recuperar cambios realizados en otras ventanas.
- Citas y tareas locales: fecha, hora, tipo, título, nota y alumno opcional. Se puede reprogramar, marcar realizada o cancelar con motivo. Conserva historial de cambios. Las citas de alumno exigen matrícula válida para esa fecha; las tareas generales no requieren alumno.
- No hay sincronización, envío de correos, invitaciones, notificaciones del sistema, calendario externo ni detección de solapamientos horarios. La vista es una lista cronológica, no una cuadrícula mensual.
- Esquema interno 7: dos nuevas tablas con auditoría técnica. Migración desde 1–6. Hacer copia cifrada previa. El modo temporal pierde cambios al cerrar.
- Pruebas: `python -m unittest -v test_agenda` (10 casos programados). Solo datos ficticios. Pendiente verificar ejecución integral y Windows.
Próxima fase: plan anual, memoria y estadísticas agregadas por curso; después completar formularios oficiales, autenticación, permisos, instalador y auditoría.

Validación de esta fase: la ejecución 48659677619 de GitHub Actions figura como fallida, sin trabajos devueltos por la consulta. La clonación local tampoco ha sido posible por resolución DNS. No se dispone de una batería de pruebas superada.


## Fase 0.14: plan anual e informes institucionales
Pestaña Plan y memoria: elegir curso académico, tipo de documento y periodo. Plan anual y memoria abarcan el año administrativo completo (1 septiembre–31 agosto, convención de la demo); el informe periódico admite fechas personalizadas dentro del curso. No se presupone que los periodos coincidan con evaluaciones oficiales.
- Plan anual: contexto, objetivos, acción tutorial, orientación académica/profesional, diversidad, coordinación, recursos, temporalización e indicadores.
- Informe periódico y memoria: apartados de valoración, cumplimiento, dificultades y mejora, con indicadores automáticos del periodo y matrícula por etapa. Se cuentan personas distintas para los indicadores de alumnado, y eventos para los de actividad; las citas se cuentan por fecha programada, no como realizadas. Un alumno puede contar en varias etapas.
- Los agregados no recuperan nombres, CIAL, notas individuales ni diagnósticos. No garantizan anonimato, especialmente con cifras bajas; revisar manualmente el contenido antes de difundir. No se presentan como estadísticas oficiales.
- Los indicadores se conservan como instantánea fechada y se pueden recalcular al guardar borradores. El profesional redacta la valoración; no hay generación automática de conclusiones. El documento revisado queda bloqueado. Se permite preparar memoria histórica de un curso cerrado.
- Vista previa y exportación PDF/DOCX/ODT con el motor compartido, marcado de demostración y confirmación de guardado local en claro, sin sobrescritura.
- Esquema interno 8: tabla institucional_demo con auditoría y migración desde esquemas 1–7. Copia cifrada previa.
- Ocho pruebas nuevas: `python -m unittest -v test_institucional`. Pendiente ejecución verificada. No introducir datos reales.
Pendiente: planificación estructurada por objetivos y actuaciones, indicadores de logro, exportación de estadísticas con control de cifras pequeñas, formatos oficiales cotejados, autenticación individual, permisos, auditoría, instalador y validación técnica.


## Fase 0.15: autenticación individual
En el modo cifrado, abrir requiere dos secretos distintos: frase de paso SQLCipher y credencial individual. No se comprueba que las frases sean diferentes; se recomienda expresamente no reutilizarlas. La primera apertura de un almacén sin cuentas permite crear el administrador inicial de prueba. No hay contraseña predeterminada. Se recomienda crear usuarios sintéticos.
```powershell
.\.venv\Scripts\python.exe demo_cifrada.py abrir
.\.venv\Scripts\python.exe demo_cifrada.py usuarios
.\.venv\Scripts\python.exe demo_cifrada.py cambiar-clave
```
- Los tres comandos solicitan la frase del almacén y las credenciales individuales mediante consola. No pasar claves como argumentos ni guardarlas en scripts.
- La cuenta individual tiene login, perfil, estado activo y verificador PBKDF2-HMAC-SHA256 de 600.000 iteraciones con sal aleatoria de 32 bytes. Longitud de frase: 16–256 caracteres. No almacena la contraseña en claro.
- Cinco fallos de una cuenta activa producen bloqueo temporal de 300 segundos. Cada lanzamiento permite tres intentos. El mensaje de error es uniforme; no constituye protección ante un atacante con acceso directo a la base o capacidad de modificar el programa.
- El administrador puede listar, crear, activar y desactivar cuentas; no puede desactivar la suya. No hay borrado de cuentas, recuperación de contraseñas olvidadas ni restablecimiento administrativo. Cada usuario puede cambiar su propia contraseña presentando la actual.
- Sesiones individuales con token aleatorio, apertura y cierre. Se cierra la sesión al salir de la aplicación (incluido el cierre por inactividad previsto). Una nueva autenticación válida cierra sesiones residuales. La administración de cuentas comprueba el rol y la sesión.
- Se registran accesos correctos/rechazados, altas, cambios de estado y cambio de contraseña, sin contraseñas ni tokens en los eventos de autenticación. No hay aún atribución individual de todos los cambios académicos, auditoría de lecturas o exportaciones.
- Los perfiles administrador y orientador **todavía comparten acceso completo a los módulos de demostración**; únicamente la gestión de cuentas está reservada al administrador. No es un control de acceso de producción. Quien conozca la clave SQLCipher y pueda acceder al fichero o al código podría eludir las comprobaciones de la aplicación. Copia/restauración siguen requiriendo solo la frase del almacén y conservan sus cuentas y verificadores.
- El modo temporal `python orienta360.py` sigue siendo independiente, sin autenticación, y no abre almacenes persistentes.
- Esquema interno 9: tres nuevas tablas, migración desde 1–8 y registro técnico de modificaciones. Hacer copia cifrada antes de actualizar. Pruebas: `python -m unittest -v test_autenticacion` (12 casos programados). Validación integral y Windows pendientes. Exclusivamente datos ficticios.


## Fase 0.16: separación de perfiles y auditoría
IMPORTANTE: cambia el comportamiento de las cuentas existentes. El administrador inicial deja de acceder a los expedientes desde el escritorio. Desde el comando usuarios, crear una cuenta de perfil orientador para trabajar con los módulos educativos.

- Administrador técnico: biblioteca pública, configuración institucional de prueba, consulta de los últimos 500 eventos de auditoría (fecha, ID de usuario, tipo, recurso, ID interno y formato). Gestión de cuentas mediante el comando usuarios.
- Orientador: gestión académica, expedientes, solicitudes, medidas, agenda, informes y memoria. Puede consultar la configuración institucional que requieren los informes, pero no modificarla ni acceder a credenciales, sesiones o registro global de auditoría.
- El escritorio cifrado instala un autorizador SQL de lista permitida por perfil sobre la conexión de trabajo y rechaza operaciones no autorizadas, DDL, ATTACH y PRAGMA. Si el motor no soporta el autorizador, no se abre el escritorio. Las operaciones de inicialización, autenticación, migración y copia se realizan fuera de este contexto.
- La tabla accesos_demo registra altas, modificaciones y eliminaciones de registros educativos y configuración mediante disparadores transaccionales con el identificador de usuario de la sesión. Las modificaciones revertidas no quedan como cambios efectuados.
- Registro explícito de consultas de grupo, historial, selección de expediente, apertura/vista previa de informes y adjuntos de prueba; las exportaciones individuales e institucionales registran intento y finalización, formato e ID del documento, sin guardar ruta, texto, contraseña o token. La escritura de un fichero y su evento posterior no son una única transacción; si falla el registro posterior puede existir un fichero ya exportado. No se audita cada consulta SQL ni toda lectura de una lista; puede haber eventos repetidos por refresco. Las acciones anteriores a 0.16 no se atribuyen retroactivamente.
- El historial técnico original audit_demo sigue existiendo. La nueva auditoría no es inmutable ni certificada; una persona con acceso directo al archivo cifrado y su clave o capacidad de modificar el programa puede eludir los controles. El administrador conserva acceso a metadatos de actividad, no al contenido del expediente mediante el escritorio. El modo temporal sigue siendo una demostración separada sin permisos.
- Queda pendiente el control por alumno/grupo asignado, roles de jefatura, tutoría, apoyo y dirección, auditoría completa de lecturas, política de conservación y gestión institucional de la clave. Los comandos de copia/restauración todavía requieren solo la frase del almacén; no están sujetos a los permisos del escritorio.
- Esquema interno 10: tabla de accesos y disparadores de atribución. Hacer copia cifrada antes de abrir un almacén anterior. Pruebas: `python -m unittest -v test_permisos` (9 casos programados con SQLite en memoria). La compatibilidad efectiva con SQLCipher y Windows está pendiente. No utilizar expedientes reales.


## Fase 0.17
Cotejo visual y textual el 10/12/2026 de los anexos EOEP VIII y Diversidad 3A, 3B y 3C, publicados en los índices oficiales del curso 2026-2027. Los tres anexos de diversidad pertenecen a la resolución 584/2026 de 24/04/2026. Los originales se conservan sin cambios en la biblioteca pública.

Desde Expediente → Informes internos → Anexo auxiliar se puede crear una ficha preparatoria ficticia, con identificación y matrícula recuperadas del expediente, campos específicos y procedencia del anexo. Los tres modelos DIV se limitan a ESO y todos al curso 2026-2027. Para 3B se puede seleccionar expresamente una valoración de competencias existente de la misma matrícula, anterior o igual a la fecha del informe, o introducir niveles manualmente. La incorporación a primer o segundo año es una elección manual, no un cálculo. En el consentimiento la opción comienza vacía, puede quedar pendiente y ninguna selección acredita consentimiento real. El segundo representante no se inventa; su ausencia deberá comprobarse por el procedimiento del centro. Los identificadores son de prueba DEMO-, no DNI reales. No se asignan firmas, acuerdos ni números de registro de entrada.

Se mantienen borradores, revisión y exportación PDF/DOCX/ODT con advertencia de modelo auxiliar no oficial. Los documentos no son reproducciones fieles ni PDF oficiales cumplimentados; no incorporan los sellos, las cláusulas completas ni las firmas o CSV de los originales. Se debe consultar y tramitar el original por el procedimiento autorizado. La revisión de la ficha solo confirma campos de prueba. No se modifica el esquema 10 ni se añaden tablas: se usan informes_demo y su auditoría existente. Se amplía el editor con desplazamiento y opciones cerradas. Ocho pruebas nuevas: python -m unittest -v test_formularios_aux. Pendiente verificar ejecución integral y Windows/SQLCipher. Pendientes: informe psicopedagógico, preinforme, dictamen, acta curricular y demás modelos, integración fiel de originales, catálogo FP y seguridad. No usar datos reales.


## Fase 0.18: documentación psicopedagógica auxiliar
Se han consultado los anexos II y III y los artículos 28, 29 y 32 de la Orden de 1 de septiembre de 2010 (BOC 181, 14/09/2010), así como el índice de instrucciones EOEP 2026-2027. Referencia: https://www.gobiernodecanarias.org/boc/2010/181/002.html . No se han verificado las plantillas editables actuales de todos los EOEP ni la aplicación de todas las disposiciones posteriores.

En Expediente → Informes internos → Anexo auxiliar se añaden cuatro guías: PIP, informe psicopedagógico con propuesta de orientación, informe psicopedagógico con dictamen integrado y actualización. Se limitan a ESO/Bachillerato en esta demo, sin pretender establecer el ámbito legal de los informes. Se reutilizan identificación, matrícula, centro y profesional de referencia. Los apartados de evaluación, condiciones personales, evidencias, apoyos y conclusiones se redactan manualmente con datos ficticios. Indicar «No procede» cuando corresponda, nunca inventar resultados de pruebas.

La actualización exige seleccionar un informe de demostración revisado del mismo alumno, de fecha no posterior, con propuesta, dictamen o actualización. Conserva ID, fecha, revisión del anterior e ID del inicial; no modifica el documento anterior. No admite PIP ni borrador como origen. Se conserva el esquema 10 y la auditoría de informes. Los documentos se exportan solo tras revisión a PDF/DOCX/ODT con rótulo no oficial. No se asignan números oficiales de EOEP, diagnósticos, firmas, visados, modalidad de escolarización ni plazos automáticos. No se ha implementado el acta de información a la familia como documento independiente, ni copia de originales firmados ni tramitación.

Pruebas: python -m unittest -v test_psicopedagogia_aux (8 casos programados). Queda pendiente ejecutar todas las pruebas, comprobar la interfaz Windows, validar normativamente las plantillas completas y garantizar la seguridad. No tratar datos reales.


## Fase 0.19
Seis asistentes nuevos en Expediente → Informes internos → Anexo auxiliar:
- Consejo orientador 2.º ESO, 3.º ESO exclusivamente para propuesta CFGB, y final de etapa o escolarización. Referencia: Orden de 31/05/2023, art. 21, anexos 5 y 6 (BOC 110, 08/06/2023), https://www.gobiernodecanarias.org/boc/2023/110/001.html . Se cotejaron visualmente las cuatro páginas de los anexos. Se recupera fecha de nacimiento si consta; los campos de intereses, itinerarios, finalidad y valoración se cumplimentan manualmente. El nivel 2/3 se comprueba; la elegibilidad y el final efectivo de escolarización requieren verificación profesional. Puede reutilizarse una valoración de la misma matrícula previa o coetánea; no selecciona itinerarios.
- Acta de información a la familia, basada en art. 32 y anexo III de Orden 01/09/2010. Vinculación obligatoria a informe psicopedagógico de demostración revisado del mismo alumno y fecha no posterior. Fecha y hora, asistentes, información comunicada, posición familiar, discrepancias y trámites pendientes. No acredita firma, entrega, conformidad ni autorización. El flujo de demo requiere informe revisado como origen, no representa todo el orden de tramitación oficial.
- Referentes curriculares ESO IX.C y PDC IX.D, instrucciones EOEP 2026-2027. Se cotejaron los folios 46–49 del original. Se puede recuperar expresamente el último registro por materia de la misma matrícula hasta la fecha del documento, con IDs y fechas. No convierte el texto en una matriz oficial ni infiere nivel de competencia. La selección manual del último nivel adecuado es independiente de PA/AD/MA/EX. La comprobación de matrícula PDC y aplicabilidad de cada materia queda a cargo del profesional.
- Exportación PDF, DOCX y ODT, advertencia de modelo auxiliar no oficial, borradores y auditoría existente. Se mantiene esquema 10. Ocho pruebas nuevas: python -m unittest -v test_orientacion_aux. Sin validación integral ni reproducción exacta de formularios. Solo datos ficticios. Próxima prioridad: catálogo curricular FP y resolución de incidencias de CI.


## Fase 0.20: currículo FP
- Nueva pestaña Currículo FP: catálogo local jerárquico (familia, ciclo, módulo, RA y CE). Primera entrada: Administración y Gestión, CFGM Gestión Administrativa, módulo 0443 Tratamiento de la documentación contable, segundo curso. Referencia estatal: RD 1631/2009, anexo I, https://www.boe.es/buscar/doc.php?id=BOE-A-2009-19148 . Cuatro RA y 34 CE (7, 8, 9 y 10 respectivamente), con etiquetas resumidas de consulta, no transcripción íntegra. Comprobar currículo autonómico, modificaciones y distribución aplicable antes de emplear el catálogo. En Canarias, contextualizar didácticamente los tributos (IGIC) sin sustituir el texto de la norma estatal.
- Expediente → Medidas educativas → Nueva medida FP (RA/CE): fecha, módulo compatible con matrícula, RA, selección de uno o varios CE, barreras, objetivos, acciones, responsable y revisión. El selector exige coincidencia de etapa, código interno del ciclo (GA) y nivel 2; no usa equivalencias por nombre. No cubre aún otras enseñanzas ni módulos.
- La referencia estructurada se valida dentro de la transacción y guarda los códigos, nombre del módulo, versión y URL de procedencia en el campo referencia existente. No se modifica la estructura de la base ni el esquema 10. Los registros de texto previos siguen disponibles, diferenciados como referencias manuales sin cotejo automático. No se pueden mezclar ambas modalidades ni introducir una referencia estructurada como texto libre.
- Para ampliar el catálogo, añadir nuevas familias/ciclos/módulos al diccionario de curriculo_fp.py con sus códigos, nivel, versión, fuente, RA y CE contrastados. Es un catálogo integrado en código, no una importación general de currículos. Las referencias previas mantienen los datos guardados; no se recalculan automáticamente al cambiar la versión. No altera los RA ni CE, no calcula calificaciones y no autoriza medidas educativas.
- Pruebas: python -m unittest -v test_curriculo_fp (9 casos programados). Pendiente ejecutar batería completa, validar interfaz Windows y confirmar vigencia autonómica del catálogo. Solo datos ficticios. Próxima fase: ampliar catálogo y generar informes de adaptación/FEOE a partir de medidas.


## Fase 0.21: censo auxiliar NEAE
Se reorienta el proyecto hacia las funciones propias del Departamento de Orientación. El catálogo curricular FP queda como consulta complementaria y no se amplía como gestor docente.

Nueva pestaña Censo NEAE (orientador, no administrador técnico): registro único por alumno y curso, con filtros por CIAL/nombre, estado y curso, necesidades educativas y respuesta, responsable, fuente documental y fecha/fundamento de revisión. Estados operativos: pendiente de documentación, seguimiento y cerrado. No constituyen clasificación oficial NEAE. No se asignan diagnósticos ni se presume que un borrador o una referencia interna acrediten NEAE. La fuente de prueba puede ser un PIP/informe revisado interno o referencia externa ficticia DEMO-. No se importan documentos reales. Se conserva historial de cambios, incluyendo valores anteriores. Se accede al expediente y se consultan las medidas del mismo alumno y curso; no se presume que todas deriven del informe seleccionado.
Las fechas se fijan manualmente según procedimiento aplicable, con fundamento obligatorio para una revisión programada. La Orden de 1/09/2010 y las instrucciones EOEP 2026-2027 son referencias a contrastar, no un algoritmo de plazos. Revisiones pendientes aparecen en la agenda por curso, con asunto genérico, y desaparecen al cerrar o cambian al reprogramar. No hay sincronización oficial, exportación masiva del censo, traslado automático de expedientes entre cursos ni aviso externo. Censo auxiliar, distinto del censo oficial de la Consejería y del anexo IV de recuento de informes EOEP.
Esquema 11, migración desde esquemas 1–10 y auditoría de tablas y consulta individual. Hacer copia cifrada previa. Acceso SQL limitado al orientador en el modo persistente; no constituye control de acceso certificado. Pruebas: python -m unittest -v test_neae (8 casos programados). Validación integral pendiente. Solo datos ficticios.
Siguiente prioridad: registro reservado de protocolos educativos, con fuentes vigentes, control de plazos y acceso restringido, sin evaluación automática de riesgo.


## Fase 0.22: registro reservado de protocolos
Fuentes públicas consultadas el 10/12/2026: índice de protocolos de Inspección, índice de formularios de riesgo suicida y Decreto 169/2026, de 30 de octubre (BOC 223, 09/11/2026): https://www.gobiernodecanarias.org/boc/2026/223/3844.html . Su disposición transitoria primera mantiene los protocolos específicos de acoso, violencia de género, riesgo suicida y protección de la infancia hasta su actualización. No se han cotejado íntegramente los procedimientos ni los anexos, y las URL de índice pueden cambiar. Verificar el original y su versión vigente en cada caso.
- Pestaña Protocolos reservados del escritorio profesional. Cinco referencias: acoso/ciberacoso, intervención ante riesgo suicida, desprotección, violencia de género y acompañamiento a alumnado trans/diversidad de género (acompañamiento, no clasificación de riesgo).
- Alta ficticia: alumno y matrícula, fecha, referencia DEMO-, función responsable y versión consultada, con fecha de revisión y fundamento opcionales. Se conserva la fuente pública seleccionada. No recopila escalas de riesgo, diagnóstico, ni evidencia clínica, ni genera recomendaciones de actuación. Las notas son administrativas de prueba.
- Registro de comunicaciones ya realizadas, coordinación, documentos de referencia, revisiones y cierre comunicado por responsables. Los estados son internos, no fases ni decisiones oficiales. No se envían comunicaciones, no se activa/cierra un protocolo real ni se sustituyen actuaciones urgentes. Ante una urgencia real, aplicar inmediatamente el procedimiento del centro y llamar al 112 cuando corresponda.
- Agenda: aviso genérico sin CIAL, identidad ni tipo de protocolo; acceder al módulo reservado para consultar. Las revisiones no se retiran por una actuación ordinaria. La fecha y su fundamento se establecen manualmente, no se calculan plazos oficiales. El ID interno se conserva en la consulta de agenda. No hay exportación masiva ni documentos oficiales cumplimentados.
- Esquema 12: dos tablas nuevas, migración de 1–11, auditoría de modificaciones y consulta de detalle, restricción SQL al perfil orientador. No hay aún permisos individuales por caso, ni certificación de seguridad. Copia cifrada antes de actualizar.
- Nueve pruebas programadas: python -m unittest -v test_protocolos. Pendiente ejecución integral y comprobación en Windows/SQLCipher. Exclusivamente datos ficticios.
Siguiente fase: absentismo y prevención del abandono escolar, coordinación educativa y seguimiento de actuaciones.


## Fase 0.23: absentismo y continuidad formativa
Referencia pública: Decreto 174/2018, de 3 de diciembre, BOC 242 de 14/12/2018, https://www.gobiernodecanarias.org/boc/2018/242/001.html y Resolución 2/2019, de 23 de enero, accesible desde el índice de instrucciones de Inspección. No se automatizan umbrales, plazos normativos ni comunicaciones. El seguimiento auxiliar no sustituye las funciones de tutoría, Jefatura, Dirección ni servicios municipales.
- Pestaña Absentismo y continuidad: un seguimiento abierto por alumno y curso; alta por absentismo comunicado, prevención del abandono o continuidad/reincorporación; origen, objetivos, responsable, fecha de revisión. Filtro por curso, CIAL/nombre y estado. Se puede acceder al expediente.
- Entrevistas, coordinación con tutoría/Jefatura/servicios externos, orientación formativa, acuerdos, revisión y cierre interno. Se conserva historial, una actuación ordinaria no modifica el aviso pendiente. Las revisiones aparecen en agenda sin CIAL ni identidad.
- Resumen voluntario de asistencia de un periodo: sesiones computadas y ausencias injustificadas, fuente de prueba DEMO-, porcentaje descriptivo. No importa ni sincroniza Pincel eKade, no pasa lista, no clasifica absentismo oficial ni suma periodos solapados. El profesional verifica la fuente y el denominador.
- Memoria e informes periódicos: dos indicadores agregados, nuevos alumnos en seguimiento y actuaciones por periodo. Los recuentos 1–4 se muestran como intervalo, no garantiza anonimato. No se recuperan notas individuales.
- Esquema 13, dos tablas nuevas, migración desde 1–12, registro de modificaciones y consulta de detalle, acceso desde perfil orientador. Copia cifrada antes de actualizar. Ocho pruebas nuevas programadas (test_asistencia). Pendiente ejecución integral, verificación en Windows y validación de seguridad. No se generan aún informes individuales específicos ni se traspasan seguimientos abiertos entre cursos. Solo datos ficticios.
Siguiente fase: orientación académica y vocacional, itinerarios y seguimiento de decisiones formativas.


## Fase 0.24: orientación académica y vocacional
- Pestaña Orientación vocacional: plan individual de seguimiento por alumno y curso, con intereses y preferencias expresadas, objetivo, responsable y revisión. Un plan abierto por alumno y curso; historial de planes cerrados.
- Entrevistas con alumnado y familia, información de itinerarios, comparación de alternativas, plan individual, decisión expresada, seguimiento, reprogramación y cierre. Se contemplan ESO, Bachillerato, FP Básica/Media/Superior, Universidad y otras alternativas. No se verifican requisitos de acceso, disponibilidad de plazas o fechas de admisión, ni se ordenan o recomiendan automáticamente itinerarios. Son categorías de consulta registradas por el profesional, no decisiones de admisión.
- Los avisos de revisión se incorporan a la agenda sin CIAL ni identidad; acceder al módulo para gestionar el seguimiento.
- Botón Crear informe: genera un borrador ORI-09 recuperando los intereses, objetivos y actuaciones del plan hasta la fecha de corte seleccionada, con ID de origen. La decisión solo se recupera si se ha registrado expresamente. No se truncan historiales extensos: requieren redacción manual. Revisar desde Expediente → Informes internos antes de exportar PDF/DOCX/ODT. No sustituye el consejo orientador oficial.
- Esquema 14, dos tablas nuevas, migración desde 1–13, auditoría de modificaciones y consulta individual. Hacer copia cifrada previa. Acceso restringido al perfil orientador en modo persistente, sin permisos por expediente todavía. Solo datos ficticios.
- Ocho pruebas nuevas programadas (test_vocacion), pendientes de ejecución verificada. Próximas prioridades: acción tutorial, coordinación externa, formularios oficiales fieles, validación técnica e instalador.


## Fase 0.25: acción tutorial y coordinación externa
- Pestaña Tutoría y coordinación, con tres apartados: Acción tutorial, Directorio y Coordinación externa.
- Actividades de tutoría, reuniones de tutores, orientación colectiva y transición entre etapas: curso, grupo opcional (o departamento), fecha prevista, título, objetivo, responsable y recursos descritos como texto. Estados prevista, realizada y cancelada. Al cerrar se registra la fecha efectiva, valoración o motivo y, opcionalmente, número de participaciones. No se registra asistencia nominal ni se sustituyen las tareas del tutor.
- Directorio de entidades exclusivamente ficticias: EOEP, servicios sociales, sanitarios, centros educativos y otros servicios públicos. Nombre FICTICIO y contacto de prueba DEMO-. No se importan contactos reales ni se envían comunicaciones.
- Coordinaciones ya realizadas: entidad, fecha, finalidad, medio, acuerdos, responsable, alumno opcional y revisión. Si se selecciona alumno se exige matrícula válida en la fecha. Completar revisión crea una coordinación sucesora que referencia el registro anterior y retira el aviso original; el campo de revisión anterior se vacía, por lo que la fecha programada original no se conserva en esa ficha. No acredita comunicaciones oficiales.
- Agenda: actividades previstas y revisiones de coordinación, estas últimas con asunto genérico, sin CIAL ni identidad. No se sincronizan calendarios externos.
- Memoria e informes periódicos: actividades programadas por fecha prevista (incluidas las canceladas), realizadas por fecha efectiva, suma de participaciones (no personas únicas; excluye valores no consignados), coordinaciones institucionales e individuales. Recuentos individuales de 1–4 agrupados en intervalo. No garantiza anonimato ni genera conclusiones automáticamente.
- Esquema 15, cuatro tablas nuevas, migración desde 1–14, auditoría de modificaciones y consultas de detalle. Copia cifrada previa. Acceso del orientador en modo persistente, sin permisos individuales por expediente todavía. Nueve pruebas programadas (test_tutoria), pendientes de ejecución verificada.
- Pendiente: reprogramación de actividades, conservación explícita de fecha original de revisión completada, adjuntos, vinculación visual de coordinaciones al expediente, informe específico del PAT y evaluación por objetivos. No usar datos reales.
Siguiente prioridad: cumplimentación fiel de formularios oficiales, simplificación de interfaz, copias gráficas, instalador y resolución de las incidencias de validación.


## Fase 0.26: prueba visual del anexo 3B
Fuente: Resolución 584/2026, 24/04/2026, índice oficial de medidas de atención a la diversidad 2026-2027: https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/index.html . Se cotejó visualmente la página del anexo 3B, que contiene un bloque de firma electrónica y verificación de la resolución de origen.
1. Actualizar dependencias: `python -m pip install --only-binary=:all: -r requirements.txt` (nuevo pypdfium2).
2. Originales oficiales → DIV-3B → Descargar / actualizar (conexión expresa al portal público).
3. Expediente ficticio ESO → Informes internos → Anexo auxiliar → AUX-DIV-3B. Introducir datos ficticios, valoraciones y decisión expresa; guardar y revisar.
4. Seleccionar informe revisado → Prueba visual anexo 3B (PDF). Se recupera la copia pública local, se comprueba su SHA-256, número de páginas, geometría y textos de control, y se renderiza una imagen recortada del cuerpo. No modifica el original. Se excluyen del recorte escudo/folio superior y bloque inferior de firma, QR, CSV y certificación de la resolución. Se genera un nuevo PDF sin reutilizar objetos, firmas ni metadatos de certificación del original.
5. Previsualizar dentro de la aplicación, comprobar todos los campos y marcas. La geometría está basada en la captura consultada; los controles de texto y tamaño no garantizan identidad de diseño. No exportar si hay cambios o solapamientos. Confirmar expresamente antes de guardar en claro y sin sobrescribir. La copia lleva advertencias visibles de demostración y huella de fuente.
El piloto NO genera un documento oficial tramitabile, no firma, no asigna registro, no certifica idoneidad. No se ha descargado el original binario en el entorno de desarrollo por error DNS, por lo que la alineación con el PDF real y el resultado en Windows quedan pendientes de comprobar. No se afirma que la copia sea fiel. Otras fichas mantienen PDF/DOCX/ODT auxiliares. Esquema 15 sin cambios. Ocho pruebas sintéticas programadas en test_anexo_visual; no sustituyen prueba visual sobre original.


## Fase 0.27: simplificación de la interfaz
- Menú lateral con las páginas ya autorizadas por el rol. Inicio y agenda es la página inicial del orientador; acceso directo a la búsqueda de expedientes por CIAL o nombre. El catálogo curricular de FP se mantiene como consulta secundaria.
- Se conserva el mecanismo de selección y actualización de las páginas existentes. El administrador técnico no obtiene accesos adicionales a expedientes. Botón de salida/cierre de sesión visible en el menú.
- Agenda: botón Abrir origen y doble clic conducen al módulo correspondiente para revisiones NEAE, asistencia, orientación, protocolos reservados y coordinación, o al expediente cuando corresponde. No selecciona automáticamente el registro reservado; no revela su identidad.
- Ventana principal adaptada al tamaño de pantalla; tablas de agenda con desplazamiento horizontal; botones de informes distribuidos en dos filas.
- Diálogos comunes con barra de desplazamiento vertical, campos narrativos multilínea, botones Guardar/Cancelar fuera de la zona desplazable y Escape para cancelar. No se altera el almacenamiento de los campos.
- Esquema 15 sin cambios. Siete pruebas nuevas programadas (test_navegacion). Comprobación aislada en Linux/Xvfb del estilo Notebook sin pestañas visibles y cambio de selección satisfactoria. No se ha ejecutado el escritorio completo ni las pruebas integrales: la descarga/clonación del repositorio sigue bloqueada por DNS y SQLCipher no está instalado en el entorno local de pruebas. Windows y escalado DPI quedan pendientes. Sin validación de seguridad para uso real.
- Próxima prioridad: inicio de sesión gráfico, gestión local de usuarios y copias cifradas verificadas. No ampliar módulos antes de completar la validación.


## Fase 0.28: acceso gráfico y mantenimiento
Con Python y dependencias del repositorio instalados, ejecutar `python lanzador.py` (o `pythonw lanzador.py` en Windows). No es aún un instalador EXE. Seleccionar una acción y el almacén local de prueba (ruta predeterminada en LOCALAPPDATA).
1. Crear almacén: confirmar dos frases independientes (almacén SQLCipher y cuenta administradora inicial), ambas de 16–256 caracteres en este flujo. No sobrescribe archivos. Si falla la inicialización de la cuenta después de crear el archivo, el siguiente acceso permite completarla.
2. Usuarios: autenticar con la frase del almacén y las credenciales individuales de un administrador. Alta de cuentas orientador/administrador, activación y desactivación de otras cuentas. Las operaciones de gestión se ejecutan en una sesión de mantenimiento separada, no levantando las restricciones SQL dentro del escritorio. Se cierra la ventana de mantenimiento tras cinco minutos de inactividad. No hay recuperación automática de contraseña.
3. Abrir sesión: desbloqueo del almacén y autenticación individual, tres intentos por apertura y bloqueo de cuenta según motor existente (cinco fallos, cinco minutos). Mantiene separación de roles, auditoría y cierre del escritorio por inactividad. Para volver a entrar, ejecutar de nuevo el lanzador.
4. Cambiar contraseña individual: autenticar y confirmar la frase actual y la nueva. No cambia la clave SQLCipher.
5. Crear copia cifrada: autenticar como administrador dentro del bloqueo exclusivo del origen, registrar la operación, copiar y validar el almacén. Elegir un destino nuevo en ubicación autorizada, nunca sincronizada.
6. Restaurar a archivo nuevo: seleccionar la copia como origen, elegir nueva ruta y autenticar con las credenciales de administrador de esa copia. La autorización se realiza en la copia provisional para no alterar el original de recuperación. Conserva clave y cuentas del respaldo; registra restauración en el destino. No sustituye automáticamente el almacén activo. Los fallos de autenticación de restauración no se acumulan en el original; el control no protege frente a quien posea el archivo, código y clave del almacén. Una copia anterior conserva las credenciales históricas. Proteger físicamente las copias y su clave. El CLI también exige cuenta administradora para copia/restauración.
7. Exclusivamente datos ficticios. El modo temporal independiente sigue disponible mediante `python orienta360.py`; no abre almacenes persistentes. No se guarda la frase del almacén en configuración. Las frases existen transitoriamente en memoria del proceso Python; no se garantiza borrado seguro de RAM. Sin gestión centralizada de claves, rotación del cifrado, política de copias automáticas, verificación de permisos del sistema operativo ni certificación de seguridad.
Esquema 15 sin cambios. Siete pruebas nuevas programadas (test_mantenimiento), incluida una prueba de copia/restauración con SQLCipher; pendientes de ejecución verificada. La copia de bajo nivel copy_checked sigue siendo una función interna de pruebas: la autorización se exige en los lanzadores, no es una frontera contra el propietario del archivo y del código. No usar expedientes reales. Pendiente instalador Windows, validación integral, firma de distribución y revisión de seguridad.


## Fase 0.29: preparación del instalador Windows
**Primer instalador de demostración compilado el 10/12/2026.** No firmado; validación de instalación en Windows Server 2022 superada, auditoría gráfica y seguridad pendientes. No es una versión de producción.

### Compilar en un equipo Windows de desarrollo
1. Obtener el código del repositorio. Usar Python 3.13 x64 y [Inno Setup 6](https://jrsoftware.org/isinfo.php), descargados de sus fuentes oficiales. No ejecutar como administrador.
2. En PowerShell, desde la raíz del proyecto:
   ```powershell
   py -3.13 -m venv .venv
   .\build-windows.ps1 -Python ".\.venv\Scripts\python.exe"
   ```
   Si ISCC no se detecta, indicar su ruta mediante `-ISCC "C:\ruta\ISCC.exe"`. Si la política institucional impide scripts PowerShell, solicitar autorización al responsable TIC; no desactivar controles de seguridad.
3. El script instala dependencias binarias en el Python indicado, comprueba dependencias, ejecuta compilación sintáctica y todas las pruebas existentes. Solo si pasan, empaqueta con PyInstaller en modo onedir sin UPX, incluyendo schema.sql y bibliotecas de ejecución. Las versiones directas están fijadas; las transitivas no están bloqueadas por hash, por lo que no se garantiza una compilación idéntica bit a bit.
4. Ejecuta el binario con --self-test y un JSON de diagnóstico. Prueba sintética: SQLCipher, clave incorrecta, lectura con SQLite ordinario, autenticación, permisos administrativos, copia, PDF/DOCX/ODT, PDFium e imagen Tk. No usa datos reales. Si falla, no continúa a Inno Setup.
5. Si todo pasa, salida esperada: release/Orienta360-0.29-DEMO-x64-Setup.exe y release/SHA256SUMS.txt. No se firma ni se publica automáticamente una release. La huella verifica integridad frente al valor esperado, no autenticidad del distribuidor.

### GitHub Actions
En Actions → Compilar instalador DEMO Windows, ejecutar Run workflow sobre main. También se activa al modificar archivos de compilación o Python. Los resultados se descargan como artefacto solo si el proceso termina correctamente. Los diagnósticos se conservan cuando están disponibles. Si el trabajo no arranca, comprobar configuración de Actions, permisos y disponibilidad del runner; no se puede atribuir a una dependencia sin registros.

### Instalación y actualización (una vez exista un binario comprobado)
Instalación por usuario, sin elevación solicitada, en %LOCALAPPDATA%\Programs\Orienta360. Acceso en menú Inicio y opcional en escritorio. El almacén predeterminado sigue en %LOCALAPPDATA%\Orienta360\demo\orienta-demo.db, fuera de la carpeta de programa. No requiere Python en el equipo de destino si el empaquetado está completo. Para actualizar: cerrar sesión, crear copia cifrada comprobada, cerrar el programa e instalar la nueva versión sobre la anterior con el mismo AppId. No se borra el almacén predeterminado al desinstalar. No guardar datos en la carpeta de programa. No hay actualizador automático. Probar instalación limpia, actualización, recuperación y desinstalación en Windows 10 y 11 antes de distribuir. Pendientes firma Authenticode, revisión de licencias de dependencias, lista completa de componentes, verificación DPI, seguridad y aprobación institucional. No usar expedientes reales.


### Resultado de compilación verificado — 10/12/2026
- [Descargar ZIP del instalador 0.29 DEMO x64](https://github.com/atreyu1968/Orienta360/actions/runs/48671460875/artifacts/16468325104) (27.651.188 bytes, disponible hasta 24/12/2026 23:22 UTC salvo cambios de conservación).
- [Registro de compilación](https://github.com/atreyu1968/Orienta360/actions/runs/48671460875/job/149598301845): 228 pruebas ejecutadas en 44,226 s; OK. Autoprueba empaquetada OK, SQLCipher 4.20.0 community. Motor PDF, DOCX, ODT, PDFium y Tk verificados mediante datos sintéticos. Inno Setup generó el EXE y publicó el ZIP con SHA256SUMS.txt.
- [Diagnóstico](https://github.com/atreyu1968/Orienta360/actions/runs/48671460875/artifacts/16466759011), disponible durante 7 días.
- Para ensayar en un equipo autorizado: extraer el ZIP, comparar Get-FileHash -Algorithm SHA256 del EXE con SHA256SUMS.txt, instalar solo si la política del centro lo permite y utilizar únicamente datos ficticios. El hash no acredita identidad del editor; no omitir alertas de seguridad. 
- Desde el menú Inicio abrir Orienta360, crear almacén de prueba, configurar cuenta administradora con frase distinta, crear orientador, acceder con esta cuenta y comprobar un expediente ficticio. Cerrar sesión y comprobar copia/restauración a una ruta nueva.
- Flujo separado Validate installer (Validar instalador DEMO 0.29): descarga este artefacto exacto, comprueba hash, instala, ejecuta autoprueba, reinstala la misma versión y desinstala, verificando conservación de un marcador sintético externo al programa. Resultado correcto en ejecución 48672054504. No equivale a una prueba en Windows 10/11 de usuario final ni a una actualización entre versiones.


### Validación del instalador y auditoría gráfica
- [Instalación, reinstalación y desinstalación verificadas](https://github.com/atreyu1968/Orienta360/actions/runs/48672054504) en Windows Server 2022 x64. Huella del EXE correcta, autoprueba instalada OK, marcador sintético fuera de carpeta de programa conservado. El marcador no es un expediente ni prueba migración de base de datos. El runner detectó y terminó un proceso temporal del desinstalador en la limpieza final; queda pendiente confirmar cierre completo y limpieza en equipos cliente.
- [Informe de validación descargable](https://github.com/atreyu1968/Orienta360/actions/runs/48672054504/artifacts/16466388850), conservación 7 días.
- Nueva auditoría gráfica: `python auditoria_ui.py`, con dependencias instaladas y escritorio gráfico disponible. Crea un almacén temporal cifrado, autentica administrador y orientador, comprueba sus páginas autorizadas, abre el expediente sintético mediante el botón y recorre todas sus pestañas. Captura excepciones de callbacks Tk y genera auditoria-ui.json. Se ejecuta en Actions → Auditoría gráfica Orienta360. No utiliza los almacenes reales del equipo ni descarga originales. Primer flujo independiente fallido sin jobs ni logs (48672567391). Se ha incorporado la auditoría como barrera obligatoria de build-windows.ps1 y el JSON a los diagnósticos del flujo de compilación. Pendiente ejecución confirmada; no sustituye pruebas de edición de cada formulario, visualización DPI, Windows cliente o revisión de protección de datos.
- No se cambia el ejecutable 0.29 publicado, la numeración ni el esquema. Las pruebas nuevas pertenecen al código de auditoría.


### Resultado de auditoría gráfica — 10/12/2026
La compilación [48672676666](https://github.com/atreyu1968/Orienta360/actions/runs/48672676666) ha superado 228 pruebas (43,303 s), navegación de 25 páginas (11 orientador, 10 expediente, 4 administrador), autoprueba empaquetada y creación del instalador. [Nuevo ZIP](https://github.com/atreyu1968/Orienta360/actions/runs/48672676666/artifacts/16468231203), 27.647.887 bytes; conservación hasta el 24/12/2026 23:30 UTC. No confundir con el artefacto 16468325104, que superó el ensayo específico de instalación/reinstalación/desinstalación. La nueva compilación no ha pasado ese ensayo específico.
Se añade auditoria_flujos.py a la auditoría gráfica: mediante los controles Tk reales, crea una actuación ficticia con texto multilínea y revisión, registra el seguimiento y cierre, verifica la retirada del aviso, crea y revisa un informe ORI-04 y exporta PDF/DOCX/ODT a un directorio temporal. Las confirmaciones y el selector de archivo se simulan; no se prueba la interacción nativa con esos diálogos. Las pruebas usan fechas fijas del curso sintético 2026-27. Ampliación superada en la ejecución 48673242076. No se modifica el esquema; solo código de pruebas y documentación. Exclusivamente datos ficticios.


### Auditoría de formularios e intervención — 10/12/2026
[Compilación 48673242076](https://github.com/atreyu1968/Orienta360/actions/runs/48673242076): 228 pruebas superadas (52,722 s), 25 pantallas recorridas y seis flujos de actuación/seguimiento/informe/exportaciones superados, autoprueba del ejecutable e instalador generados correctamente. [Descargar ZIP de esta compilación](https://github.com/atreyu1968/Orienta360/actions/runs/48673242076/artifacts/16469416600) (27.652.365 bytes, conservación hasta el 24/12/2026 23:34 UTC). No se ha repetido el ensayo independiente de instalación/reinstalación/desinstalación sobre este artefacto.
Nueva ampliación auditoria_modulos.py, integrada en auditoria_ui.py: seis flujos adicionales con controles Tk reales y almacén temporal cifrado. Importación del CSV de ejemplo y comprobación de dos matrículas, absentismo (recuento y cierre), orientación vocacional (decisión expresa e informe derivado), protocolos (constancia y cierre auxiliar), tutoría (evaluación y métricas de memoria), directorio/coordinación (revisión). Se comprueba que los avisos reservados no contienen CIAL ni alumno_id. Los diálogos de confirmación están simulados; no verifica todas las opciones, errores, permisos individuales ni toda la confidencialidad. Resultado de esta ampliación pendiente. No cambia la versión ni el esquema. No usar datos reales.


### Auditoría de módulos educativos — 10/12/2026
[Compilación 48673664173](https://github.com/atreyu1968/Orienta360/actions/runs/48673664173): 228 pruebas superadas (56,262 s), 25 pantallas y 12 flujos funcionales (incluidos CSV, absentismo, orientación vocacional, protocolos, acción tutorial y coordinación) superados; autoprueba del EXE e instalador correctos. [ZIP de esta compilación](https://github.com/atreyu1968/Orienta360/actions/runs/48673664173/artifacts/16468007666), 27.643.775 bytes, conservación hasta el 24/12/2026 23:36 UTC. Pendiente repetir el ensayo independiente de instalación sobre este artefacto.
Se ha detectado que el aviso NEAE aún incluía CIAL e identificador de alumno en agenda. Se modifica neae.pending para que devuelva aviso genérico sin ambos identificadores, como en otros seguimientos reservados. El acceso desde agenda lleva al módulo NEAE. No cambia el esquema de base de datos. Se refuerza test_neae.py.
Nueva auditoria_apoyos.py: importa un alumno sintético ESO mediante el selector de CSV simulado, registra valoración competencial, crea y revisa informe psicopedagógico auxiliar y actualización vinculada, reutiliza valoración en ficha auxiliar PDC, propone y aplica medida educativa, vincula informe a seguimiento NEAE, verifica las medidas asociadas y cierra seguimiento con retirada de aviso. No valida el PDF original oficial ni sustituye evaluación profesional; verifica datos sintéticos. Se incorpora como requisito previo a compilar. Pendiente resultado de esta ampliación. El ZIP anterior no contiene el cambio de privacidad NEAE. Exclusivamente datos ficticios.


### Auditoría de apoyos educativos y prueba de originales — 10/12/2026
[Compilación 48674223913](https://github.com/atreyu1968/Orienta360/actions/runs/48674223913): 228 pruebas superadas (55,450 s), 25 pantallas y 16 flujos funcionales, incluido informe psicopedagógico auxiliar y actualización vinculada, reutilización de competencias en ficha PDC, medida educativa y censo NEAE con aviso sin identificadores. Autoprueba empaquetada e instalador correctos. [ZIP de esta compilación](https://github.com/atreyu1968/Orienta360/actions/runs/48674223913/artifacts/16469595887), 27.650.289 bytes, conservación hasta el 24/12/2026 23:40 UTC. No ha repetido el ensayo independiente de instalación/reinstalación/desinstalación.
Anexo 3B: fuente cotejada visualmente el 10/12/2026 en el índice oficial de la Resolución 584/2026 (24/04/2026): https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/index.html . La descarga binaria local sigue bloqueada por DNS. Nuevo script auditoria_original_3b.py: ejecutar `python auditoria_original_3b.py --confirmar-descarga-publica --salida auditoria-original-3b` (destino inexistente). Descarga exclusivamente el PDF público, genera dos copias ficticias y PNG comparativos, conserva huella y verifica marcadores y original intacto. No abre almacenes. El JSON informa de render técnico; la revisión visual sigue pendiente incluso si ok=true. No acredita fidelidad ni validez administrativa. El flujo independiente 48674693793 falló sin jobs ni logs; la comprobación se incorpora al final de windows-installer.yml con continue-on-error, separada de la barrera obligatoria de compilación. No se incluyen los ejemplos ni los originales en el EXE. Pendiente resultado y cotejo visual de los ejemplos, después otros anexos 3A/3C y EOEP. Se mantiene la limitación exclusiva a datos ficticios.


### Resultado sobre el original 3B y revisión visual — 10/12/2026
[Compilación 48674859806](https://github.com/atreyu1968/Orienta360/actions/runs/48674859806): 228 pruebas superadas (45,278 s), 25 pantallas y 16 flujos; autoprueba y compilación correctas. [ZIP instalador](https://github.com/atreyu1968/Orienta360/actions/runs/48674859806/artifacts/16469516533) (27.652.405 bytes, hasta 24/12/2026); [dos PDF ficticios, PNG comparativos y JSON](https://github.com/atreyu1968/Orienta360/actions/runs/48674859806/artifacts/16469700917) (hasta 17/12/2026). Descarga real del original confirmada, SHA-256 `cae63d6b961b65a073b5ac796a286d0ceb4577d5f2512e0429496d1e22b96ae4`; ambas opciones renderizadas y original intacto.
Se descargó el ZIP de auditoría e inspeccionaron las dos imágenes generadas: campos identificativos y ocho competencias legibles, selección diferenciada; marca de casilla demasiado ancha y restos del punteado en el año. Se ajustan las líneas base y el tamaño de letra, y se sustituye la marca por un cuadrado interior. El acceso desde la aplicación rechaza versiones del PDF cuyo hash no coincida con el original cotejado; los ensayos directos de render conservan su independencia para examinar futuros originales. Dos pruebas nuevas programadas (rechazo de original no cotejado y formato de hash). El nuevo ajuste requiere repetir generación y revisión visual: NO está en el ZIP anterior. Fuente oficial de los anexos 3A/3B/3C: https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/index.html . Se cotejaron las tres páginas; 3A/3C tienen campos y compromisos diferentes y espacios para firmas, que deberán mantenerse sin cumplimentar como firmas. No se han integrado todavía sus motores. Solo datos ficticios; no es un documento tramitabile.


## Fase 0.30 — Redacción asistida local y confidencialidad
La nueva fase NO incorpora un modelo generativo, API, conexión a proveedor externo, telemetría ni dependencias nuevas. Se trata de un motor determinista de composición de notas profesionales y citas de evidencias que conserva su contenido. No promete anonimizar datos ni autoriza el uso de expedientes reales. El acceso a originales públicos, por decisión expresa, sigue siendo independiente de este motor.
- En Expediente individual → Informes internos → crear o editar borrador → Redacción local: elegir apartado permitido, estilo narrativo/esquemático, escribir o ajustar notas, seleccionar hasta ocho evidencias pertinentes si están disponibles, generar vista previa, confirmar inserción, revisar y guardar. No modifica campos hasta que se acepta; nunca revisa o exporta automáticamente.
- Las consultas se restringen al alumno, curso y fecha del informe; recuperan objetivos, resúmenes, acuerdos o notas de seguimiento según el significado del apartado, no protocolos, adjuntos ni datos de otras personas. Otros apartados narrativos admiten solo notas aportadas por el profesional. No se infieren hechos, diagnósticos, conclusiones de necesidades, dictámenes, decisiones PDC, consentimientos ni firmas. No se crean informes oficiales.
- En Plan y memoria → Abrir / editar → Redacción local: composición exclusivamente de notas del profesional, sin consulta individual ni generación automática de estadísticas o interpretaciones.
- La procedencia de los apartados individuales se guarda en el JSON cifrado del informe: versión del motor, estilo, referencias y huellas SHA-256 de las evidencias, indicador de notas manuales y huella del texto. No duplica las notas en metadatos. Se vuelve a comprobar al guardar; si cambia la fuente antes del guardado, se exige regenerar. Si se edita el texto generado, se retira la atribución del motor. El documento institucional no incorpora todavía esta trazabilidad por campo. No se modifica esquema 15 ni los exportadores existentes.
- El asistente no usa sockets, HTTP, servicios externos ni archivos temporales. Las notas y evidencias se mantienen en memoria y en el almacén; no se garantiza borrado seguro de RAM, protección frente a malware, portapapeles, capturas, copias de seguridad o sincronización del sistema operativo. Las exportaciones siguen siendo archivos sin cifrar en el destino autorizado. Se requiere revisión profesional y evaluación de riesgos institucional.
- Diez nuevas pruebas programadas en test_redaccion_local.py y un flujo gráfico adicional en auditoria_flujos.py. Compilación 0.30 pendiente de verificación. El instalador anterior [0.29 verificado](https://github.com/atreyu1968/Orienta360/actions/runs/48675482049/artifacts/16467928989) superó 230 pruebas y 16 flujos; [auditoría 3B](https://github.com/atreyu1968/Orienta360/actions/runs/48675482049/artifacts/16467794411) generó dos ejemplos correctos técnicamente, nueva revisión visual pendiente. Ninguno incluye redacción local. Solo datos ficticios.
- Próxima fase: ampliar biblioteca de fragmentos por apartados con variantes de redacción profesional; conservar separación estricta de generación genérica externa y datos de expediente. No integrar API externa con expedientes. Modelos locales únicamente opcionales y previa validación institucional.


## Fase 0.31 — Biblioteca de expresiones profesionales
La [compilación 0.30](https://github.com/atreyu1968/Orienta360/actions/runs/48677144453) superó 240 pruebas, 25 pantallas y 17 flujos, incluida la redacción local y su trazabilidad. [Instalador 0.30](https://github.com/atreyu1968/Orienta360/actions/runs/48677144453/artifacts/16469722589) (27.665.439 bytes, conservación hasta el 24/12/2026 23:58 UTC). Sin firma, sin ensayo de instalación específico de ese artefacto.
La nueva fase 0.31 incorpora una biblioteca estática de 136 temas de redacción en 12 ámbitos (408 variantes de estructura: 3 por tema), con cobertura exacta de los 64 apartados narrativos permitidos por redaccion_local.py. No son 408 observaciones ni una biblioteca de 2.500 fragmentos independientes. Elaboración genérica asistida por IA, revisión profesional pendiente.
- En Redacción local → Biblioteca de expresiones: elegir apartado, buscar tema, seleccionar explícitamente, leer orientación, introducir una nota constatada, seleccionar estilo, previsualizar y confirmar. El texto se añade a las notas sin sobrescribirlas. No se inserta ninguna frase sin aportación explícita de información. Los valores se conservan literalmente, salvo espacios exteriores. Límite 3.000 caracteres para el dato y límite global del apartado.
- Tres estructuras: narrativo, registro descriptivo, esquemático. Los 12 ámbitos: aprendizaje 12, curricular 12, comunicación 10, autonomía 10, contexto 12, familia 10, orientación 12, medidas 12, seguimiento 12, coordinación 10, institucional 12 y registro 12.
- No hay acceso a red, IA externa, importación de bibliotecas remotas, diagnósticos ni decisiones automáticas. Los temas están restringidos por apartado. Las plantillas no acreditan hechos ni eficacia de medidas. El profesional debe aportar y verificar contenido pertinente; usar solo datos ficticios.
- Los fragmentos aceptados se consideran notas aportadas por el profesional en la trazabilidad existente. Todavía no se persiste el identificador de la estructura individual ni se habilita edición/importación de bibliotecas. El esquema 15 no cambia. Conserva los controles de revisión y exportación de la 0.30.
- Nueve nuevas pruebas programadas y una comprobación gráfica adicional; 249 pruebas y 18 flujos previstos, pendientes de ejecución verificada. Código 0.31 publicado; no confundir con instalador 0.30. Se mantienen pendientes revisión de seguridad, validación de Windows cliente, aprobación institucional y firma digital.


## Fase 0.32 — Informe guiado, varios apartados en una sesión
La [compilación 0.31](https://github.com/atreyu1968/Orienta360/actions/runs/48678181980) superó 249 pruebas (43,874 s), 25 pantallas y 18 flujos. [Instalador 0.31](https://github.com/atreyu1968/Orienta360/actions/runs/48678181980/artifacts/16470896322), 27.679.258 bytes; conservación hasta el 25/12/2026 00:06 UTC. No firmado, pendiente ensayo de instalación específico.
En el editor de un informe individual o de plan/memoria, pulse Informe guiado. El panel de apartados indica Con contenido, Manual, Pendiente o Preparado. Solo permite preparar campos narrativos vacíos autorizados. Seleccione un apartado, aporte notas, elija opcionalmente expresiones de biblioteca y hasta ocho evidencias pertinentes del mismo alumno, curso y fecha; genere la vista previa con Preparar apartado antes de cambiar de campo. Las notas no preparadas se pierden al navegar o cancelar. Tras preparar los apartados deseados, pulse Insertar apartados preparados y confirme. Se comprueba el informe, la revisión, el propietario, las evidencias y que no se sobrescriban textos. Se insertan los apartados en el editor, no en la base de datos hasta pulsar Guardar borrador o Guardar y revisar. No genera diagnósticos, decisiones de escolarización, firmas o consentimientos, ni completa campos sin datos. Los apartados institucionales solo admiten notas, sin evidencia individual. Conserva trazabilidad por campo en informes individuales mediante el motor 1.0; aún no existe trazabilidad por campo para documentos institucionales. No cambia el esquema 15 ni introduce dependencias o red.
Diez pruebas nuevas y un flujo gráfico adicional previstos: 259 pruebas y 19 flujos, pendientes de ejecución verificada. Se mantiene la modalidad DEMO exclusivamente ficticia, revisión profesional obligatoria, firma y validación institucional pendientes. La generación es determinista, no un modelo lingüístico ni una garantía de anonimización.


## Fase 0.33 — Laboratorio de plantillas genéricas
La [compilación 0.32](https://github.com/atreyu1968/Orienta360/actions/runs/48678964120) superó 259 pruebas (50,917 s), 25 pantallas y 19 flujos; [instalador 0.32](https://github.com/atreyu1968/Orienta360/actions/runs/48678964120/artifacts/16470537362), 27.688.098 bytes, hasta el 25/12/2026 00:11 UTC. Sin firma ni ensayo específico de instalación.
La versión 0.33 incorpora un laboratorio accesible desde el lanzador antes de abrir un almacén. El usuario elige un tema público de los 136 del catálogo, un estilo de los tres admitidos y 3, 5 u 8 variantes. Se genera una petición de catálogo cerrado, no existe un campo libre que se concatene a ella y no se consulta la base de datos. El botón Copiar petición pública copia exclusivamente el prompt construido por el motor. No incluye API, claves, navegador automático, conexión o envío a terceros. El uso de un proveedor externo autorizado se realiza manualmente, fuera de Orienta360.
1. Copiar solo la petición pública y pegarla en un servicio autorizado; no añadir datos del alumnado, documentos ni información identificativa del centro.
2. Pegar únicamente JSON genérico devuelto, pulsar Comprobar JSON y revisar cada variante. Se valida esquema exacto, tema, estilo, cantidad, una única variable [[OBSERVACION]], caracteres y longitud, duplicados y correspondencia con la solicitud. No se ejecuta código de la respuesta.
3. Guardar recurso revisado exige confirmación expresa. Los paquetes genéricos se guardan SIN CIFRAR en %LOCALAPPDATA%/Orienta360/plantillas-genericas, con nombre por hash y sin sobrescribir. No deben contener datos personales. La comprobación de sintaxis no detecta necesariamente nombres, diagnósticos o afirmaciones; no garantiza anonimización ni neutralidad. La huella comprueba integridad, no autenticidad, firma ni revisión independiente. El directorio debe estar protegido por la política del equipo.
4. En Redacción local o Informe guiado → Biblioteca de expresiones → Recursos revisados, seleccionar una estructura compatible, introducir una nota constatada, previsualizar y confirmar. La sustitución se hace localmente, sin modificar el paquete ni remitir información al laboratorio. La biblioteca queda abierta para seguir trabajando o pulsar Cancelar. El texto se integra en las notas profesionales; no se conserva todavía la referencia individual al recurso en el informe. Los recursos no sustituyen decisiones ni informes oficiales.
5. Diez pruebas unitarias adicionales, una auditoría gráfica del laboratorio antes de crear el almacén temporal y una del uso de recursos en el editor. Resultado previsto: 269 pruebas, 20 flujos de escritorio y una comprobación separada del laboratorio; pendiente ejecución verificada. La respuesta de IA utilizada en pruebas es simulada, no se ha contratado ni consultado ningún proveedor externo. No cambia el esquema 15 ni se incorporan dependencias.
No es aislamiento por proceso o sistema operativo; el laboratorio carece de ruta de acceso al almacén en su diseño y solo se abre desde el lanzador. No impide que una persona copie datos manualmente fuera de la aplicación. Mantener uso exclusivo de datos ficticios hasta evaluación de riesgos, revisión profesional e institucional y validación de seguridad.


## Fase 0.34 — Trazabilidad de informes y revisión de evidencias
La [compilación 0.33](https://github.com/atreyu1968/Orienta360/actions/runs/48679905091) superó 269 pruebas (40,511 s), 25 pantallas, 20 flujos de escritorio y la auditoría separada del laboratorio. [Instalador 0.33](https://github.com/atreyu1968/Orienta360/actions/runs/48679905091/artifacts/16471703189), 27.704.241 bytes; conservación hasta el 25/12/2026 00:17 UTC. Sin firma ni ensayo específico de instalación.
En los informes individuales, planes y memorias, pulse **Procedencia e historial**. El panel muestra los apartados vacíos, manuales, asistidos o editados tras la generación. Para los textos asistidos muestra versión del motor, estilo, referencias de evidencias, tema y variante de biblioteca o identificador por hash del paquete genérico y número de variante, y huellas SHA-256. Las referencias nuevas se verifican contra el fragmento original al guardar. Las notas y los fragmentos se mantienen temporalmente en memoria para su comprobación; no se duplican en los metadatos persistidos. Si se edita el texto completo se elimina su atribución automática; si se modifica un fragmento antes de componer, no se acredita su referencia.
Al marcar un informe individual como revisado, se comprueba que las evidencias persistidas siguen disponibles, pertenecen al mismo alumno y curso y no exceden la fecha del informe, con comparación de fechas y huellas de contenido. Si una evidencia cambió o desapareció, se bloquea el cierre mientras permanezca la atribución obsoleta. El profesional debe revisar y regenerar o redactar manualmente el apartado. No se alteran informes ya revisados. La presencia de una fuente no certifica la corrección educativa del texto.
Se conserva un historial local acotado a las últimas 100 revisiones guardadas: número de revisión, estado de revisión, apartado modificado, huellas anterior y posterior y presencia de procedencia anterior y nueva. No registra cada pulsación, ni conserva copias completas de versiones anteriores, ni es un registro firmado o inmutable. El histórico previo a esta versión no puede reconstruirse. En planes y memorias se incorpora por primera vez la procedencia narrativa; no se admiten evidencias individuales. Las estadísticas institucionales conservan su circuito separado.
El esquema 15 no cambia. Los metadatos se guardan en el JSON del documento dentro del almacén cifrado; los recursos genéricos siguen sin cifrar y deben carecer de datos personales. No se transmiten referencias, notas o textos a proveedores de IA. La huella no equivale a firma digital ni acredita la identidad del profesional. Las referencias de biblioteca se registran desde esta versión, sin reconstrucción retrospectiva; una regeneración puede perder las referencias antiguas de fragmentos no seleccionados nuevamente.
Diez pruebas adicionales y un flujo gráfico adicional previstos: 279 pruebas, 21 flujos de escritorio y comprobación separada del laboratorio. Compilación 0.34 pendiente de verificación. Solo datos ficticios hasta evaluación de riesgos, aprobación institucional y auditoría de seguridad.


## Fase 0.35 — Banco experimental de IA local, sin acceso a informes
La [compilación 0.34](https://github.com/atreyu1968/Orienta360/actions/runs/48681094174) superó 279 pruebas (61,028 s), 25 pantallas y 21 flujos, más auditoría del laboratorio. [Instalador 0.34](https://github.com/atreyu1968/Orienta360/actions/runs/48681094174/artifacts/16472420503), 27.712.252 bytes, conservación hasta el 25/12/2026 00:25 UTC. No firmado, pendiente ensayo específico de instalación.
La versión 0.35 añade al lanzador **IA local experimental (solo casos sintéticos)**. El asistente determinista y la biblioteca siguen siendo el modo ordinario; no requieren instalar Ollama ni modelos. Esta primera integración solo permite comparar reformulación y resumen de cinco casos ficticios estáticos. No abre un almacén, no recibe texto libre, no copia expedientes, no inserta respuestas en informes ni guarda resultados. No se conecta automáticamente al arrancar.
Requisitos para ensayo: responsable TIC autoriza e instala por separado Ollama y un modelo local compatible. Consulte https://docs.ollama.com/faq y https://docs.ollama.com/api/generate . Configurar OLLAMA_HOST=127.0.0.1:11434 y OLLAMA_NO_CLOUD=1, reiniciar Ollama y comprobar el indicador de nube desactivada en sus registros. TIC debe impedir salida a Internet y acceso entrante de otros equipos para el servicio y sus procesos auxiliares durante las pruebas. No exponer mediante proxy, túnel, red de centro ni servidor remoto. Descargar modelos solo en el proceso de aprovisionamiento autorizado y separado, sin expedientes. Las etiquetas admitidas por el banco son qwen2.5:1.5b/3b/7b, llama3.2:1b/3b, gemma3:1b/4b; no se garantiza que todos sean adecuados para cada ordenador o idioma. No se incluyen modelos en el instalador.
El banco exige confirmación expresa, detecta modelos preinstalados mediante GET /api/tags, limita a etiquetas conocidas con formato GGUF y huella de 64 hexadecimales, rechaza indicadores remotos declarados, comprueba el identificador de modelo antes y después de POST /api/generate. Conexión HTTP directa a loopback con puerto fijo; no permite URL arbitraria, DNS externo, proxy, redirección, descarga ni fallback. Petición limitada a catálogo sintético; respuesta acotada, generación no streaming y keep_alive=0. El tiempo de espera del socket no es un límite global de duración. Cerrar la ventana descarta el resultado, pero no garantiza cancelar la inferencia que ya se inició.
La aplicación NO puede certificar que el servidor que escucha en loopback sea confiable, que realmente respete la configuración, que no acceda a archivos del usuario, que no registre contenido o que no retransmita peticiones. El digest anunciado por el servicio tampoco es una verificación independiente del binario o modelo. Se requiere aislamiento OS/red y revisión de registros, permisos, memoria y almacenamiento antes de considerar uso con datos reales. Las respuestas pueden inventar o alterar hechos, cantidades, negaciones e incertidumbres: comparar siempre con el original. No automatizar diagnósticos, evaluación, clasificación o decisiones. No habilita el tratamiento de expedientes reales.
Diez nuevas pruebas con HTTP simulado: 289 pruebas previstas; no se ha ejecutado inferencia con Ollama real ni verificado su aislamiento. La interfaz experimental requiere ensayo manual en Windows, independiente de los 21 flujos anteriores. Esquema 15 intacto; ninguna dependencia de IA añadida al instalador. Compilación 0.35 pendiente de resultado. Próxima fase: auditoría de confidencialidad, incluyendo aislamiento y límites del servicio experimental, antes de cualquier integración con informes.


## Fase 0.36 — Refuerzo de confidencialidad
La [compilación 0.35](https://github.com/atreyu1968/Orienta360/actions/runs/48742194263) superó 289 pruebas (34,835 s), 25 pantallas y 21 flujos, más auditoría del laboratorio. [Instalador 0.35](https://github.com/atreyu1968/Orienta360/actions/runs/48742194263/artifacts/16498888544), 27.727.541 bytes, conservación hasta el 25/12/2026 08:10 UTC. No firmado, pendiente ensayo específico de instalación. El banco IA fue probado con HTTP simulado, no con inferencia real.

**Exportaciones:** PDF, DOCX, ODT y copia visual 3B solo se guardan desde la interfaz en %LOCALAPPDATA%/Orienta360/exportaciones-demo, con nombres DEMO de 16 dígitos hexadecimales generados aleatoriamente. Mantener el nombre propuesto y la extensión. Se rechazan rutas ajenas, subcarpetas, enlaces y puntos de reanálisis detectados, unidades no fijas en Windows y archivos existentes. Escritura exclusiva y limpieza de fichero parcial en errores detectados de escritura. No se restringen por este mecanismo las copias cifradas ni los originales públicos. Los documentos siguen SIN CIFRAR: TIC debe proteger carpeta, ACL, volumen, copias, sincronización y política de borrado. No es una defensa frente a usuarios maliciosos con acceso al sistema de archivos ni frente a carreras de sustitución de rutas.

**Consulta pública:** cerrar la sesión y abrir Recursos públicos y originales oficiales en el lanzador. Se conservan el catálogo, las descargas expresas y la consulta de currículo. En el escritorio cifrado se deshabilitan las acciones de navegador, descarga de originales y enlaces de protocolos y currículo. La comprobación de integridad local y cumplimentación visual del 3B siguen disponibles. Esto separa los flujos de interfaz, no aplica un cortafuegos al sistema operativo ni prueba que el proceso completo carezca de otras comunicaciones. Los recursos públicos y el banco de IA requieren uso deliberado y autorización TIC.

**Pruebas previstas:** 10 pruebas unitarias nuevas de exportación, una prueba gráfica de destino rechazado y una de botones externos deshabilitados en sesión cifrada; 299 pruebas y 23 flujos de escritorio previstos, pendientes de ejecución verificada. Se mantiene esquema 15 y no se modifica el motor IA experimental para admitir expedientes.

**Pendiente:** ensayo de instalación y actualización sobre Windows 10/11, validación de bloqueo y cierre con diálogos modales, inspección de memoria y archivos temporales, ACL y cifrado de disco, copias y restauración en equipos reales, registros, revisión de dependencias y aislamiento del servicio Ollama. Revisar con responsable TIC y delegado de protección de datos, valorar necesidad de evaluación de impacto y documentar autorización institucional antes de introducir datos reales. La auditoría no constituye certificación de cumplimiento del RGPD. Uso exclusivo de datos ficticios.


## Revisión 0.36.1 — Cierre seguro de sesiones
La [compilación 0.36](https://github.com/atreyu1968/Orienta360/actions/runs/48743262162) superó 299 pruebas (59,438 s), 25 pantallas y 23 flujos, incluida la denegación de destinos de exportación externos y el bloqueo de consultas públicas en sesiones cifradas. [Instalador 0.36](https://github.com/atreyu1968/Orienta360/actions/runs/48743262162/artifacts/16500845387), 27.730.545 bytes; conservación hasta el 25/12/2026 08:19 UTC. Sin firma ni ensayo específico de instalación.

Nueva revisión: sesion_segura.py usa un reloj monotónico y un máximo de cinco minutos. No reinicia el plazo por el mero movimiento del ratón, solo por eventos de teclado, botón o rueda. Una sesión vencida no se reactiva. Comprueba el plazo cada 250 ms cuando el bucle Tk puede ejecutarse. En el escritorio cifrado, tanto el cierre voluntario como el automático revocan el autorizador SQL antes de destruir las ventanas; el contexto restricted restaura el autorizador al salir para permitir registrar el cierre y cerrar la conexión. La gestión de cuentas comprueba el plazo antes y después de operaciones y antes del alta tras los diálogos de contraseña. El cierre descarta los cambios que todavía no se han guardado. No se modifica el esquema.

Siete nuevas pruebas de temporización y una de revocación SQL (incluida una consulta previamente ejecutada). Se añade auditoria_sesion.py, prueba con SQLCipher y un diálogo modal Tk, que exige revocación antes de cerrar y denegación de la consulta posterior, además de invalidación de la sesión. Resultado previsto: 307 pruebas y 24 flujos, pendiente verificación. No es una prueba de todos los diálogos nativos de Windows ni una garantía de expiración durante operaciones bloqueantes. No impide capturas, acceso de otros procesos, inspección de memoria o un usuario que controle el sistema. Las operaciones de acceso inicial, cambio de contraseña y copias requieren revisión adicional de sus diálogos. Mantener bloqueo de pantalla institucional y permisos de Windows. Sin tratamiento de expedientes reales.


## Fase 0.37 — Piloto de acuerdos oficiales 3A y 3C
La [compilación 0.36.1](https://github.com/atreyu1968/Orienta360/actions/runs/48744148416) superó 307 pruebas (60,476 s), 25 pantallas y 24 flujos, incluida la expiración con modal Tk y revocación SQL previa. [Instalador 0.36.1](https://github.com/atreyu1968/Orienta360/actions/runs/48744148416/artifacts/16500981153), 27.729.472 bytes, conservación hasta el 25/12/2026 08:24 UTC; sin firma ni ensayo específico de instalación.
Cotejo de ambos PDF públicos (páginas completas y distribución visual) el 11/12/2026, índice oficial de Resolución 584/2026 del 24/04/2026: https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/index.html .
Nuevo piloto anexos_acuerdo_visual.py: utiliza fichas auxiliares revisadas de 3A (PROMECO) y 3C (PDC); identificación sintética de dirección, centro, representante, DNI ficticio, alumnado, nivel, domicilio y lugar previsto; selección expresa de primer/segundo año PDC. No genera firmas, fecha de firma ni acredita consentimiento. El domicilio 3C no tiene línea claramente delimitada en el original; se muestra como nota auxiliar fuera del cuerpo y requiere cotejo. Se conserva el cuerpo y se excluye la certificación de la resolución. Advertencias de copia ficticia sin validez. Se exige original de una página, geometría, anclas, hash y campos válidos; las coordenadas todavía requieren revisión de las copias generadas.
La lista APPROVED está vacía: el nuevo render permanece bloqueado por defecto y no se integra aún en el escritorio. Solo auditoria_original_acuerdos.py puede ejercitarlo con audit=True, con tres ejemplos sintéticos predefinidos, sin consultar almacenes. Descarga los originales públicos, comprueba hash e integridad y genera PDF y PNG de ejemplo; resultado técnico independiente de la compilación. Nueve pruebas nuevas programadas (316 en total previstas). No se cambia versión del instalador 0.36.1 ni el esquema; la fase 0.37 se encuentra en desarrollo. No habilitar 3A/3C hasta inspeccionar todos los campos y fijar las huellas exactas. No usar expedientes reales.


### Revisión visual y habilitación 0.37 — 11/12/2026
[Auditoría 48746757607](https://github.com/atreyu1968/Orienta360/actions/runs/48746757607): 316 pruebas superadas (50,686 s), compilación y comprobaciones documentales 3A/3B/3C correctas. [Tres ejemplos 3A/3C y PNG de originales](https://github.com/atreyu1968/Orienta360/actions/runs/48746757607/artifacts/16501941740), hasta 18/12/2026 08:41 UTC. Se descargó el ZIP y se inspeccionaron las tres imágenes junto a los recortes de los originales: campos legibles en los ejemplos, ambas casillas PDC diferenciadas correctamente, fechas y firmas vacías, cláusulas y tabla de tratamiento conservadas visualmente. Algunas etiquetas quedan muy próximas al texto insertado; el domicilio de 3C sigue como nota auxiliar de demostración fuera del cuerpo, pues no se identifica una línea inequívoca. No se acredita fidelidad para todos los valores, ni validez administrativa.
Se fijan las huellas SHA-256 de los originales cotejados: DIV-3A `3a39cd80257872b403c14789fa8ee19718a42b84d43677a95b855a9b3bed4fc1`; DIV-3C `c4b38e355ade1fe446e2dfb2975993b6542be173d8b682a4c382a2451bf88a32`. En el lanzador, descargue los originales públicos, cierre la consulta y abra el almacén; en Expediente → Informes internos → Anexo auxiliar, cree una ficha 3A, 3B o 3C y revise. Para 3A/3C use director y representante FICTICIO, DNI, domicilio y lugar DEMO-. Seleccione el informe revisado y pulse Prueba visual anexos 3A / 3B / 3C (PDF). Compruebe toda la página y confirme explícitamente antes de guardar en la carpeta local DEMO. No hay firma ni fecha automática. El motor 3A/3C rechaza una versión no cotejada. No se modifican los originales. Se mantiene la exportación sin cifrar de datos ficticios.
Se añaden dos flujos gráficos en auditoria_apoyos.py: creación de ficha revisada, previsualización, bloqueo del botón hasta confirmación y escritura PDF en destino local. Usan originales sintéticos con hash autorizado temporalmente para comprobar el circuito, no la fidelidad visual de los PDF oficiales. 316 pruebas unitarias y 26 flujos previstos; la compilación 0.37 aún debe verificarse. No se modifican esquema ni políticas de privacidad. [Último instalador comprobado 0.36.1, compilación del piloto](https://github.com/atreyu1968/Orienta360/actions/runs/48746757607/artifacts/16502036579), hasta 25/12/2026 08:41 UTC, no incluye la nueva habilitación de escritorio. Los flujos independientes tests.yml, original-3b.yml y ui-audit.yml también registraron fallos, pendientes de diagnóstico; la compilación obligatoria sí pasó. Uso exclusivo ficticio hasta validación institucional.

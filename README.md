# Orienta360
Gestión integral de la orientación educativa para IES de Canarias.

## Estado: 0.1 — prototipo de biblioteca documental
Demostración sin datos personales, no apta para gestionar expedientes reales. El repositorio es público: nunca subir datos de alumnado, informes cumplimentados, bases de datos, secretos ni copias de seguridad.

## Puesta en marcha
Clonar el repositorio y abrir `index.html` en el navegador (cuando esté publicado). No requiere servidor para consultar el catálogo. También puede servirse con `python3 -m http.server 8080` en un entorno de pruebas.

## Alcance previsto
- Biblioteca documental, fuentes, versiones y ámbito de aplicación.
- Solicitudes, expedientes, entrevistas, agenda, seguimiento y generación de informes.
- Atención a la diversidad, orientación académica y profesional, convivencia y FP (incluida FEOE).
- Formularios integrados, borradores, validación profesional, exportación y memoria anual.

## Fuentes de partida
Consultadas el 10/12/2026:
- [EOEP 2026-2027: instrucciones y nueve anexos](https://www.gobiernodecanarias.org/educacion/web/servicios/eoep/instrucciones-de-organizacion-y-funcionamiento/)
- [Medidas de atención a la diversidad 2026-2027: resolución 584/2026 y anexos](https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/)
- [Orden de 1 de septiembre de 2010: informes psicopedagógicos](https://www.gobiernodecanarias.org/boc/2010/181/002.html)
- [Orden de 31 de mayo de 2023: evaluación y consejo orientador](https://www.gobiernodecanarias.org/boc/2023/110/001.html)
- [Protocolos y formularios de intervención ante riesgo suicida](https://www.gobiernodecanarias.org/educacion/web/alumnado-familias/protocolos/formularios_intervencion/index.html)

El catálogo referencia los índices oficiales, no reproduce ni sustituye los originales. Queda pendiente su descarga, revisión individual, control de versión y validación por orientación. Las propuestas internas deben distinguirse de los modelos oficiales.

## Arquitectura propuesta (pendiente de implementación)
Servidor privado Linux, PHP y SQLite fuera de la raíz web, HTTPS, autenticación institucional o gestionada, autorización por expediente y función. Roles: orientación, dirección, tutoría y profesorado con información limitada a sus competencias. Administrador técnico sin acceso ordinario al contenido psicopedagógico. Exportación a PDF/DOCX desde plantillas verificadas.

## Requisitos antes de producción
- Autorización del responsable del tratamiento y consulta al delegado de protección de datos; evaluación de riesgos y, si procede, EIPD.
- Control de acceso en servidor, MFA, cifrado, registro de accesos y cambios, copias cifradas y restauración probada.
- Minimización, plazos de conservación, gestión de derechos y separación de datos especialmente sensibles.
- No transmitir información de alumnado a servicios IA externos no autorizados.
- No sustituir procedimientos oficiales, aplicaciones corporativas ni la valoración profesional.
- Pruebas de seguridad, accesibilidad y validación funcional con datos ficticios.
- No habilitar gestión de expedientes reales hasta superar los requisitos.

## Hoja de ruta
1. Biblioteca de fuentes y catálogo (fase inicial).
2. Descarga y validación de originales, inventario de campos.
3. Prototipos de formularios con datos sintéticos.
4. Backend seguro y control de permisos.
5. Generador de informes y seguimiento.
6. Auditoría y piloto autorizado.

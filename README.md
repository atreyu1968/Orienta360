# Orienta360 — Escritorio
Gestión integral de la orientación educativa para IES de Canarias.

## Estado: 0.1 — demostración de biblioteca documental
Aplicación de escritorio, Windows 10/11 como plataforma inicial. Sin servidor web, sin nube, sin telemetría ni cuentas externas. No apta todavía para expedientes reales. El repositorio es público: nunca publicar datos de alumnado, informes cumplimentados, bases de datos, secretos o copias.

## Ejecutar la demostración
Con Python 3 y Tk instalado:
```
python orienta360.py
```
El catálogo funciona sin conexión; los enlaces oficiales solo se abren al pulsarlos. No almacena datos de alumnado. El código de la demostración se publica separadamente.

## Arquitectura objetivo
- Interfaz nativa de escritorio (Python/Tk para la demostración; tecnología definitiva sujeta a evaluación de accesibilidad y mantenimiento).
- Base local SQLite con cifrado integral mediante SQLCipher u otra alternativa auditada; cifrado del equipo mediante BitLocker cuando esté disponible. SQLite estándar no cifra la información.
- Claves protegidas mediante mecanismos del sistema operativo y recuperación institucional controlada. Sin claves embebidas.
- Inicio de sesión local vinculado a cuentas individuales autorizadas, bloqueo automático, permisos efectivos, auditoría de acceso y modificación.
- Documentos adjuntos y copias cifrados, restauración probada. Exportaciones PDF/DOCX explícitas y bajo control del profesional.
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

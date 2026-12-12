-- Orienta360 multiusuario: prototipo exclusivamente sintético.
-- Ejecutar como propietario de esquema, nunca como cuenta de aplicación en producción.
BEGIN;
CREATE SCHEMA IF NOT EXISTS orienta;
SET LOCAL search_path TO orienta, pg_catalog;
CREATE TABLE usuarios (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 login text NOT NULL UNIQUE CHECK(login ~ '^[a-z0-9][a-z0-9_.-]{2,39}$'),
 rol text NOT NULL CHECK(rol IN ('administrador','orientador')),
 digest text NOT NULL,
 activo boolean NOT NULL DEFAULT true
);
CREATE TABLE terminales (
 id uuid PRIMARY KEY,
 nombre text NOT NULL,
 autorizado boolean NOT NULL DEFAULT false
);
CREATE TABLE sesiones (
 token_hash bytea PRIMARY KEY CHECK(octet_length(token_hash)=32),
 usuario_id bigint NOT NULL REFERENCES usuarios(id),
 terminal_id uuid NOT NULL REFERENCES terminales(id),
 creada timestamptz NOT NULL DEFAULT now(),
 actividad timestamptz NOT NULL DEFAULT now(),
 expira timestamptz NOT NULL,
 revocada timestamptz,
 CHECK(expira>creada)
);
CREATE INDEX sesiones_usuario ON sesiones(usuario_id);
CREATE TABLE cursos_academicos (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 inicio integer NOT NULL UNIQUE CHECK(inicio BETWEEN 1900 AND 2200),
 fin integer GENERATED ALWAYS AS (inicio+1) STORED,
 estado text NOT NULL DEFAULT 'planificado' CHECK(estado IN ('planificado','activo','cerrado'))
);
CREATE UNIQUE INDEX curso_activo ON cursos_academicos(estado) WHERE estado='activo';
CREATE TABLE alumnado (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 cial text UNIQUE CHECK(cial IS NULL OR cial ~ '^Z00Z[0-9]{5}[A-Z]$'),
 nombre text NOT NULL CHECK(nombre LIKE 'FICTICIO%'),
 apellidos text NOT NULL CHECK(apellidos='PRUEBA')
);
-- Un grupo pertenece a un curso concreto. La matrícula anual no duplica el CIAL.
CREATE TABLE grupos (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 curso_id bigint NOT NULL REFERENCES cursos_academicos(id),
 ensenanza text NOT NULL CHECK(ensenanza IN ('ESO','BACH','FPB','CFGM','CFGS','OTRAS')),
 nivel text NOT NULL CHECK(length(nivel) BETWEEN 1 AND 60),
 codigo text NOT NULL CHECK(codigo ~ '^[A-Z0-9][A-Z0-9_-]{0,19}$'),
 UNIQUE(curso_id,ensenanza,nivel,codigo),
 UNIQUE(id,curso_id)
);
CREATE TABLE matriculas (
 alumno_id bigint NOT NULL REFERENCES alumnado(id),
 curso_id bigint NOT NULL REFERENCES cursos_academicos(id),
 grupo_id bigint NOT NULL,
 creada timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(alumno_id,curso_id),
 FOREIGN KEY(grupo_id,curso_id) REFERENCES grupos(id,curso_id)
);
CREATE INDEX matriculas_grupo ON matriculas(grupo_id);
CREATE TABLE movimientos_matricula (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 alumno_id bigint NOT NULL,
 curso_id bigint NOT NULL,
 grupo_anterior bigint,
 grupo_nuevo bigint NOT NULL,
 fecha timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(alumno_id,curso_id) REFERENCES matriculas(alumno_id,curso_id),
 FOREIGN KEY(grupo_anterior,curso_id) REFERENCES grupos(id,curso_id),
 FOREIGN KEY(grupo_nuevo,curso_id) REFERENCES grupos(id,curso_id)
);
CREATE TABLE acceso_expediente (
 usuario_id bigint REFERENCES usuarios(id),
 alumno_id bigint REFERENCES alumnado(id),
 editar boolean NOT NULL DEFAULT false,
 PRIMARY KEY(usuario_id,alumno_id)
);
CREATE TABLE informes (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 alumno_id bigint NOT NULL REFERENCES alumnado(id),
 curso_id bigint NOT NULL REFERENCES cursos_academicos(id),
 autor_id bigint NOT NULL REFERENCES usuarios(id),
 titulo text NOT NULL,
 contenido jsonb NOT NULL DEFAULT '{}',
 estado text NOT NULL DEFAULT 'borrador' CHECK(estado IN ('borrador','revisado')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 modificado timestamptz NOT NULL DEFAULT now()
);
-- Historial de revisiones: el rol técnico solo puede consultar, no alterar.
CREATE TABLE informe_versiones (
 informe_id bigint NOT NULL REFERENCES informes(id),
 revision bigint NOT NULL CHECK(revision>0),
 titulo text NOT NULL,
 contenido jsonb NOT NULL,
 estado text NOT NULL CHECK(estado IN ('borrador','revisado')),
 fecha timestamptz NOT NULL,
 editor_id bigint REFERENCES usuarios(id),
 terminal_id uuid REFERENCES terminales(id),
 origen text NOT NULL CHECK(origen IN ('creacion','edicion','migracion')),
 PRIMARY KEY(informe_id,revision)
);
CREATE FUNCTION orienta.archivar_revision() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,orienta AS $hist$
DECLARE editor bigint;
DECLARE terminal uuid;
BEGIN
 IF TG_OP='UPDATE' AND NEW.revision<>OLD.revision+1 THEN
   RAISE EXCEPTION 'La revisión debe avanzar exactamente una unidad';
 END IF;
 editor:=NULLIF(current_setting('orienta.editor_id',true),'')::bigint;
 terminal:=NULLIF(current_setting('orienta.terminal_id',true),'')::uuid;
 IF TG_OP='INSERT' THEN
   editor:=COALESCE(editor,NEW.autor_id);
 END IF;
 INSERT INTO orienta.informe_versiones(informe_id,revision,titulo,contenido,estado,fecha,editor_id,terminal_id,origen)
 VALUES(NEW.id,NEW.revision,NEW.titulo,NEW.contenido,NEW.estado,NEW.modificado,editor,terminal,
        CASE WHEN TG_OP='INSERT' THEN 'creacion' ELSE 'edicion' END);
 RETURN NEW;
END
$hist$;
REVOKE ALL ON FUNCTION orienta.archivar_revision() FROM PUBLIC;
CREATE TRIGGER archivar_informe AFTER INSERT OR UPDATE ON orienta.informes
 FOR EACH ROW EXECUTE FUNCTION orienta.archivar_revision();
-- Contrato de cierre de modelos internos v1; mantener sincronizado con structured_reports.py.
CREATE FUNCTION orienta.contenido_completo(titulo text, payload jsonb) RETURNS boolean
 LANGUAGE plpgsql IMMUTABLE SET search_path=pg_catalog,orienta AS $complete$
DECLARE expected_code text;
DECLARE expected_fields text[];
BEGIN
 CASE titulo
 WHEN 'DEMO · Informe individual de orientación vocacional' THEN expected_code:='ORI-09'; expected_fields:=ARRAY['Intereses y preferencias expresadas','Objetivos del plan','Alternativas y actuaciones registradas','Decisión expresada y próximos pasos'];
 WHEN 'DEMO · Entrevista con el alumnado' THEN expected_code:='ORI-04'; expected_fields:=ARRAY['Motivo y objetivo','Información relevante','Acuerdos','Seguimiento'];
 WHEN 'DEMO · Entrevista familiar' THEN expected_code:='ORI-05'; expected_fields:=ARRAY['Motivo','Información educativa relevante','Acuerdos','Seguimiento'];
 WHEN 'DEMO · Plan individual de intervención' THEN expected_code:='ORI-13'; expected_fields:=ARRAY['Necesidades observadas','Objetivos','Actuaciones y responsables','Indicadores y revisión'];
 WHEN 'DEMO · Informe de seguimiento' THEN expected_code:='ORI-14'; expected_fields:=ARRAY['Objetivos previos','Actuaciones realizadas','Evolución observada','Propuestas y revisión'];
 WHEN 'DEMO · Informe de cierre' THEN expected_code:='ORI-15'; expected_fields:=ARRAY['Motivo inicial','Actuaciones realizadas','Resultados','Recomendaciones posteriores'];
 WHEN 'DEMO · Asesoramiento al profesorado' THEN expected_code:='ORI-16'; expected_fields:=ARRAY['Consulta','Orientaciones metodológicas','Medidas propuestas','Seguimiento'];
 WHEN 'DEMO · Adaptación de las condiciones de evaluación' THEN expected_code:='FP-02'; expected_fields:=ARRAY['Barreras observadas','Medidas de accesibilidad y evaluación','Responsables','Comprobación de resultados de aprendizaje'];
 WHEN 'DEMO · Apoyo durante la FEOE' THEN expected_code:='FP-03'; expected_fields:=ARRAY['Necesidades funcionales','Medidas de apoyo y accesibilidad','Coordinación y responsables','Seguimiento'];
 WHEN 'DEMO · Preinforme psicopedagógico — borrador auxiliar' THEN expected_code:='AUX-PSI-PIP'; expected_fields:=ARRAY['Motivo y origen de la evaluación','Trayectoria escolar y respuesta a medidas previas','Condiciones personales relevantes para la educación','Competencia y referente curricular','Procesos de aprendizaje y valoración cognitiva','Aspectos socioafectivos','Comunicación y lenguaje','Conclusiones, orientaciones y propuesta de PEP'];
 WHEN 'DEMO · Informe psicopedagógico con propuesta — borrador auxiliar' THEN expected_code:='AUX-PSI-PROP'; expected_fields:=ARRAY['Motivo y origen de la evaluación','Trayectoria escolar y respuesta a medidas previas','Condiciones personales relevantes para la educación','Competencia y referente curricular','Procesos de aprendizaje y valoración cognitiva','Aspectos socioafectivos','Comunicación y lenguaje','Estilo de aprendizaje','Contexto del aula y del centro','Contexto familiar y social','Conclusiones profesionales y necesidades educativas','Apoyos y recursos propuestos','Adaptaciones por materia, cuando procedan','Orientaciones educativas y seguimiento','Instrumentos y documentos de referencia','Información a responsables legales: acta y fecha de ejemplo','Plazo de revisión previsto','Propuesta de orientación psicoeducativa'];
 WHEN 'DEMO · Informe psicopedagógico con dictamen — borrador auxiliar' THEN expected_code:='AUX-PSI-DICT'; expected_fields:=ARRAY['Motivo y origen de la evaluación','Trayectoria escolar y respuesta a medidas previas','Condiciones personales relevantes para la educación','Competencia y referente curricular','Procesos de aprendizaje y valoración cognitiva','Aspectos socioafectivos','Comunicación y lenguaje','Estilo de aprendizaje','Contexto del aula y del centro','Contexto familiar y social','Conclusiones profesionales y necesidades educativas','Apoyos y recursos propuestos','Adaptaciones por materia, cuando procedan','Orientaciones educativas y seguimiento','Instrumentos y documentos de referencia','Información a responsables legales: acta y fecha de ejemplo','Plazo de revisión previsto','Propuesta razonada de escolarización','Justificación de apoyos y modalidad','Comprobaciones y visados pendientes'];
 WHEN 'DEMO · Actualización psicopedagógica — borrador auxiliar' THEN expected_code:='AUX-PSI-ACT'; expected_fields:=ARRAY['Motivo de actualización','Evolución y evidencias desde el informe previo','Apartados modificados','Respuesta educativa y recursos revisados','Cambios en dictamen o propuesta, si proceden','Información a responsables legales','Próxima revisión y trámites pendientes'];
 WHEN 'DEMO · Acta de información familiar — ficha auxiliar' THEN expected_code:='AUX-PSI-FAMILIA'; expected_fields:=ARRAY['Hora de reunión HH:MM','Asistentes (datos ficticios)','Conclusiones comunicadas','Medidas y propuesta explicadas','Posición familiar expresada','Observaciones o discrepancias','Trámites y firmas pendientes'];
 WHEN 'DEMO · Ficha preparatoria — consentimiento informado' THEN expected_code:='AUX-EOEP-VIII'; expected_fields:=ARRAY['Responsable legal 1 (ficticio)','DNI de prueba 1','Responsable legal 2 (ficticio)','DNI de prueba 2','Lugar de firma previsto','Opción comunicada para el ejemplo'];
 WHEN 'DEMO · Ficha preparatoria — acuerdo PROMECO' THEN expected_code:='AUX-DIV-3A'; expected_fields:=ARRAY['Director/a (ficticio)','Representante legal (ficticio)','DNI de prueba','Domicilio de notificación ficticio','Lugar de firma previsto'];
 WHEN 'DEMO · Ficha preparatoria — idoneidad PDC' THEN expected_code:='AUX-DIV-3B'; expected_fields:=ARRAY['Tutor/a (ficticio)','CCL','CP','STEM','CD','CPSAA','CC','CE','CCEC','Año de PDC determinado por equipo docente'];
 WHEN 'DEMO · Ficha preparatoria — acuerdo PDC' THEN expected_code:='AUX-DIV-3C'; expected_fields:=ARRAY['Director/a (ficticio)','Representante legal (ficticio)','DNI de prueba','Domicilio de notificación ficticio','Lugar de firma previsto','Año de PDC acordado'];
 WHEN 'DEMO · Consejo orientador 2.º ESO — ficha auxiliar' THEN expected_code:='AUX-CO-2'; expected_fields:=ARRAY['Logro de objetivos','CCL','CP','STEM','CD','CPSAA','CC','CE','CCEC','Intereses expresados por el alumnado','Itinerario acordado por equipo docente','Observaciones y justificación','Tutor/a (ficticio)','Director/a (ficticio)'];
 WHEN 'DEMO · Consejo orientador 3.º ESO para CFGB — ficha auxiliar' THEN expected_code:='AUX-CO-3'; expected_fields:=ARRAY['Logro de objetivos','CCL','CP','STEM','CD','CPSAA','CC','CE','CCEC','Intereses expresados por el alumnado','Itinerario acordado por equipo docente','Observaciones y justificación','Tutor/a (ficticio)','Director/a (ficticio)','Título CFGB propuesto'];
 WHEN 'DEMO · Consejo orientador final de ESO/escolarización — ficha auxiliar' THEN expected_code:='AUX-CO-FIN'; expected_fields:=ARRAY['Finalidad','Logro de objetivos','CCL','CP','STEM','CD','CPSAA','CC','CE','CCEC','Intereses expresados por el alumnado','Itinerario acordado por equipo docente','Observaciones y justificación','Tutor/a (ficticio)','Director/a (ficticio)'];
 WHEN 'DEMO · Acta de referente curricular ESO — ficha auxiliar IX.C' THEN expected_code:='AUX-REF-ESO'; expected_fields:=ARRAY['Materias o ámbitos y referentes curriculares','Último nivel adecuado CCL','Último nivel adecuado CP','Último nivel adecuado STEM','Último nivel adecuado CD','Último nivel adecuado CPSAA','Último nivel adecuado CC','Último nivel adecuado CE','Último nivel adecuado CCEC','Evidencias y fecha de reunión','Asistentes y materias (datos ficticios)','Director/a (ficticio)'];
 WHEN 'DEMO · Acta de referente curricular PDC — ficha auxiliar IX.D' THEN expected_code:='AUX-REF-PDC'; expected_fields:=ARRAY['Año PDC confirmado','Materias o ámbitos y referentes curriculares','Último nivel adecuado CCL','Último nivel adecuado CP','Último nivel adecuado STEM','Último nivel adecuado CD','Último nivel adecuado CPSAA','Último nivel adecuado CC','Último nivel adecuado CE','Último nivel adecuado CCEC','Evidencias y fecha de reunión','Asistentes y materias (datos ficticios)','Director/a (ficticio)'];
 ELSE
   RETURN payload IN ('{"demo":"A"}'::jsonb,'{"demo":"B"}'::jsonb,'{"demo":"C"}'::jsonb);
 END CASE;
 IF jsonb_typeof(payload) IS DISTINCT FROM 'object' THEN RETURN false; END IF;
 IF NOT (payload ?& ARRAY['modelo','version','campos'])
 OR (SELECT count(*) FROM jsonb_object_keys(payload))<>3
 OR payload->'modelo' IS DISTINCT FROM to_jsonb(expected_code)
 OR payload->'version' IS DISTINCT FROM '1'::jsonb
 OR jsonb_typeof(payload->'campos') IS DISTINCT FROM 'object' THEN RETURN false; END IF;
 IF NOT ((payload->'campos') ?& expected_fields)
 OR (SELECT count(*) FROM jsonb_object_keys(payload->'campos'))<>cardinality(expected_fields) THEN RETURN false; END IF;
 IF expected_code='AUX-EOEP-VIII' AND ((payload->'campos'->>'Responsable legal 2 (ficticio)'='') <> (payload->'campos'->>'DNI de prueba 2'='')) THEN RETURN false; END IF;
 RETURN NOT EXISTS (SELECT 1 FROM jsonb_each(payload->'campos') AS f(k,v)
 WHERE NOT (CASE
 WHEN expected_code='AUX-EOEP-VIII' AND k IN ('Responsable legal 2 (ficticio)','DNI de prueba 2') AND v='""'::jsonb THEN true
 WHEN expected_code='AUX-EOEP-VIII' AND k='Opción comunicada para el ejemplo' THEN v IN ('"Pendiente"'::jsonb,'"Consiente"'::jsonb,'"No consiente"'::jsonb)
 WHEN expected_code IN ('AUX-DIV-3B','AUX-DIV-3C') AND k IN ('Año de PDC determinado por equipo docente','Año de PDC acordado') THEN v IN ('"Primer año"'::jsonb,'"Segundo año"'::jsonb)
 WHEN expected_code IN ('AUX-DIV-3B','AUX-CO-2','AUX-CO-3','AUX-CO-FIN') AND k IN ('CCL','CP','STEM','CD','CPSAA','CC','CE','CCEC') THEN v IN ('"PA"'::jsonb,'"AD"'::jsonb,'"MA"'::jsonb,'"EX"'::jsonb)
 WHEN expected_code IN ('AUX-CO-2','AUX-CO-3','AUX-CO-FIN') AND k='Logro de objetivos' THEN v IN ('"Alcanzados"'::jsonb,'"No alcanzados"'::jsonb,'"En proceso"'::jsonb)
 WHEN expected_code='AUX-CO-FIN' AND k='Finalidad' THEN v IN ('"Final de etapa"'::jsonb,'"Final de escolarización"'::jsonb)
 WHEN expected_code='AUX-CO-3' AND k='Itinerario acordado por equipo docente' THEN v IN ('"CFGB"'::jsonb)
 WHEN expected_code='AUX-REF-PDC' AND k='Año PDC confirmado' THEN v IN ('"1.º PDC"'::jsonb,'"2.º PDC"'::jsonb)
 WHEN expected_code='AUX-REF-ESO' AND k LIKE 'Último nivel adecuado %' THEN v IN ('"Sin valorar"'::jsonb,'"1.º Primaria"'::jsonb,'"2.º Primaria"'::jsonb,'"3.º Primaria"'::jsonb,'"4.º Primaria"'::jsonb,'"5.º Primaria"'::jsonb,'"6.º Primaria"'::jsonb,'"1.º ESO"'::jsonb,'"2.º ESO"'::jsonb,'"3.º ESO"'::jsonb,'"4.º ESO"'::jsonb)
 WHEN expected_code='AUX-REF-PDC' AND k LIKE 'Último nivel adecuado %' THEN v IN ('"Sin valorar"'::jsonb,'"1.º ESO"'::jsonb,'"2.º ESO"'::jsonb,'"1.º PDC"'::jsonb,'"2.º PDC"'::jsonb)
 WHEN expected_code LIKE 'AUX-%' AND k LIKE 'DNI de prueba%' THEN v IN ('"DEMO-001"'::jsonb,'"DEMO-002"'::jsonb)
 WHEN expected_code LIKE 'AUX-%' AND position('(ficticio)' in k)>0 THEN v IN ('"FICTICIO Persona A"'::jsonb,'"FICTICIO Persona B"'::jsonb)
 WHEN expected_code='AUX-PSI-FAMILIA' AND k='Hora de reunión HH:MM' THEN v IN ('"09:00"'::jsonb,'"10:30"'::jsonb,'"12:00"'::jsonb)
 WHEN expected_code='AUX-PSI-FAMILIA' AND k='Posición familiar expresada' THEN v IN ('"Conformidad expresada"'::jsonb,'"Discrepancia expresada"'::jsonb,'"Sin opinión recabada"'::jsonb)
 ELSE v IN ('"DEMO · Ejemplo A"'::jsonb,'"DEMO · Ejemplo B"'::jsonb,'"DEMO · Ejemplo C"'::jsonb) END));
END
$complete$;
CREATE FUNCTION orienta.proteger_informe_revisado() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog,orienta AS $close$
BEGIN
 IF OLD.estado='revisado' THEN
   RAISE EXCEPTION 'Informe revisado: modificación no permitida' USING ERRCODE='23514';
 END IF;
 IF TG_OP='DELETE' THEN
   RETURN OLD;
 END IF;
 IF NEW.estado='revisado' AND (NOT orienta.contenido_completo(NEW.titulo,NEW.contenido)
 OR NEW.contenido IS DISTINCT FROM OLD.contenido OR NEW.titulo IS DISTINCT FROM OLD.titulo
 OR NEW.autor_id IS DISTINCT FROM OLD.autor_id OR NEW.alumno_id IS DISTINCT FROM OLD.alumno_id
 OR NEW.curso_id IS DISTINCT FROM OLD.curso_id) THEN
   RAISE EXCEPTION 'La validación solo puede cerrar el contenido guardado' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END
$close$;
CREATE TRIGGER proteger_revisado BEFORE UPDATE OR DELETE ON orienta.informes
 FOR EACH ROW EXECUTE FUNCTION orienta.proteger_informe_revisado();
-- Instantánea académica al crear el informe; independiente de sus revisiones.
CREATE TABLE informe_contexto (
 informe_id bigint PRIMARY KEY REFERENCES informes(id),
 datos jsonb NOT NULL CHECK(jsonb_typeof(datos)='object')
);
-- Configuración institucional y perfiles profesionales ficticios.
CREATE TABLE centro_config (
 id integer PRIMARY KEY CHECK(id=1),
 denominacion text NOT NULL CHECK(denominacion LIKE 'FICTICIO %' AND length(denominacion) BETWEEN 10 AND 160),
 codigo text NOT NULL CHECK(codigo ~ '^DEMO-[0-9]{4,8}$'),
 municipio text NOT NULL CHECK(municipio LIKE 'FICTICIO %' AND length(municipio) BETWEEN 10 AND 100),
 eoep text NOT NULL CHECK(eoep='' OR (eoep LIKE 'FICTICIO %' AND length(eoep) BETWEEN 10 AND 100)),
 logo_gobierno bytea CHECK(logo_gobierno IS NULL OR octet_length(logo_gobierno) BETWEEN 1 AND 65536),
 logo_centro bytea CHECK(logo_centro IS NULL OR octet_length(logo_centro) BETWEEN 1 AND 65536),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0)
);
CREATE TABLE perfil_profesional (
 usuario_id bigint PRIMARY KEY REFERENCES usuarios(id),
 nombre text NOT NULL CHECK(nombre LIKE 'FICTICIO %' AND length(nombre) BETWEEN 10 AND 160),
 cargo text NOT NULL CHECK(cargo IN ('Orientador/a','Jefatura del Departamento de Orientación')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0)
);
CREATE FUNCTION orienta.capturar_contexto_informe() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,orienta AS $snapshot$
DECLARE previous_id bigint;
DECLARE previo jsonb;
BEGIN
 IF NEW.titulo IN ('DEMO · Actualización psicopedagógica — borrador auxiliar','DEMO · Acta de información familiar — ficha auxiliar') THEN
   previous_id:=NULLIF(current_setting('orienta.previous_id',true),'')::bigint;
   SELECT jsonb_build_object('id',i.id,'revision',i.revision,'titulo',i.titulo,
     'fecha',i.modificado,'inicial_id',COALESCE((ic.datos->'informe_previo'->>'inicial_id')::bigint,i.id))
   INTO previo FROM orienta.informes i
   JOIN orienta.cursos_academicos c ON c.id=i.curso_id
   LEFT JOIN orienta.informe_contexto ic ON ic.informe_id=i.id
   WHERE i.id=previous_id AND i.alumno_id=NEW.alumno_id AND i.estado='revisado'
     AND i.titulo IN ('DEMO · Informe psicopedagógico con propuesta — borrador auxiliar','DEMO · Informe psicopedagógico con dictamen — borrador auxiliar','DEMO · Actualización psicopedagógica — borrador auxiliar')
     AND c.inicio<=(SELECT inicio FROM orienta.cursos_academicos WHERE id=NEW.curso_id)
     AND i.modificado<=NEW.modificado;
   IF previo IS NULL THEN RAISE EXCEPTION 'Informe previo no compatible' USING ERRCODE='23514'; END IF;
 END IF;
 INSERT INTO orienta.informe_contexto(informe_id,datos)
 SELECT NEW.id,jsonb_build_object(
   'cial',a.cial,'nombre',a.nombre,'apellidos',a.apellidos,
   'curso_inicio',c.inicio,'curso_fin',c.fin,
   'ensenanza',g.ensenanza,'nivel',g.nivel,'grupo',g.codigo,
   'grupo_id',g.id,'autor',u.login,'centro',cc.denominacion,
   'centro_codigo',cc.codigo,'municipio',cc.municipio,'eoep',cc.eoep,
   'centro_revision',cc.revision,
   'logo_gobierno',replace(encode(cc.logo_gobierno,'base64'),chr(10),''),
   'logo_gobierno_sha256',encode(sha256(cc.logo_gobierno),'hex'),
   'logo_centro',replace(encode(cc.logo_centro,'base64'),chr(10),''),
   'logo_centro_sha256',encode(sha256(cc.logo_centro),'hex'),'profesional_nombre',pp.nombre,
   'profesional_cargo',pp.cargo,'profesional_revision',pp.revision,
   'capturado',NEW.modificado,'origen','creacion','informe_previo',previo)
 FROM orienta.alumnado a
 JOIN orienta.matriculas m ON m.alumno_id=a.id AND m.curso_id=NEW.curso_id
 JOIN orienta.grupos g ON g.id=m.grupo_id AND g.curso_id=m.curso_id
 JOIN orienta.cursos_academicos c ON c.id=m.curso_id
 JOIN orienta.usuarios u ON u.id=NEW.autor_id
 LEFT JOIN orienta.centro_config cc ON cc.id=1
 LEFT JOIN orienta.perfil_profesional pp ON pp.usuario_id=u.id
 WHERE a.id=NEW.alumno_id
 AND (NEW.titulo NOT IN ('DEMO · Preinforme psicopedagógico — borrador auxiliar','DEMO · Informe psicopedagógico con propuesta — borrador auxiliar','DEMO · Informe psicopedagógico con dictamen — borrador auxiliar','DEMO · Actualización psicopedagógica — borrador auxiliar','DEMO · Acta de información familiar — ficha auxiliar') OR g.ensenanza IN ('ESO','BACH'))
 AND (NEW.titulo NOT IN ('DEMO · Ficha preparatoria — consentimiento informado','DEMO · Ficha preparatoria — acuerdo PROMECO','DEMO · Ficha preparatoria — idoneidad PDC','DEMO · Ficha preparatoria — acuerdo PDC','DEMO · Acta de referente curricular ESO — ficha auxiliar IX.C','DEMO · Acta de referente curricular PDC — ficha auxiliar IX.D') OR c.inicio=2026)
 AND (NEW.titulo NOT IN ('DEMO · Ficha preparatoria — acuerdo PROMECO','DEMO · Ficha preparatoria — idoneidad PDC','DEMO · Ficha preparatoria — acuerdo PDC','DEMO · Consejo orientador 2.º ESO — ficha auxiliar','DEMO · Consejo orientador 3.º ESO para CFGB — ficha auxiliar','DEMO · Consejo orientador final de ESO/escolarización — ficha auxiliar','DEMO · Acta de referente curricular ESO — ficha auxiliar IX.C','DEMO · Acta de referente curricular PDC — ficha auxiliar IX.D') OR g.ensenanza='ESO')
 AND (NEW.titulo<>'DEMO · Consejo orientador 2.º ESO — ficha auxiliar' OR g.nivel='2')
 AND (NEW.titulo<>'DEMO · Consejo orientador 3.º ESO para CFGB — ficha auxiliar' OR g.nivel='3');
 IF NEW.titulo IN ('DEMO · Preinforme psicopedagógico — borrador auxiliar','DEMO · Informe psicopedagógico con propuesta — borrador auxiliar','DEMO · Informe psicopedagógico con dictamen — borrador auxiliar','DEMO · Actualización psicopedagógica — borrador auxiliar','DEMO · Acta de información familiar — ficha auxiliar','DEMO · Ficha preparatoria — consentimiento informado','DEMO · Ficha preparatoria — acuerdo PROMECO','DEMO · Ficha preparatoria — idoneidad PDC','DEMO · Ficha preparatoria — acuerdo PDC','DEMO · Consejo orientador 2.º ESO — ficha auxiliar','DEMO · Consejo orientador 3.º ESO para CFGB — ficha auxiliar','DEMO · Consejo orientador final de ESO/escolarización — ficha auxiliar','DEMO · Acta de referente curricular ESO — ficha auxiliar IX.C','DEMO · Acta de referente curricular PDC — ficha auxiliar IX.D') AND NOT FOUND THEN
   RAISE EXCEPTION 'Matrícula auxiliar no compatible' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END
$snapshot$;
REVOKE ALL ON FUNCTION orienta.capturar_contexto_informe() FROM PUBLIC;
CREATE TRIGGER capturar_contexto AFTER INSERT ON orienta.informes
 FOR EACH ROW EXECUTE FUNCTION orienta.capturar_contexto_informe();
CREATE TABLE auditoria (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 fecha timestamptz NOT NULL DEFAULT now(),
 usuario_id bigint REFERENCES usuarios(id),
 terminal_id uuid REFERENCES terminales(id),
 accion text NOT NULL,
 informe_id bigint REFERENCES informes(id),
 alumno_id bigint REFERENCES alumnado(id),
 grupo_id bigint REFERENCES grupos(id)
);
-- El servicio deberá ejecutar autorización, actualización optimista y auditoría
-- dentro de la misma transacción; no exponer estas tablas a los terminales.
COMMIT;

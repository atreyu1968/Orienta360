-- DEMO: propietario, después de 006, servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes IN ACCESS EXCLUSIVE MODE;
CREATE OR REPLACE FUNCTION orienta.contenido_completo(titulo text, payload jsonb) RETURNS boolean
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
 RETURN NOT EXISTS (SELECT 1 FROM jsonb_each(payload->'campos') AS f(k,v)
 WHERE NOT (CASE
 WHEN expected_code='AUX-PSI-FAMILIA' AND k='Hora de reunión HH:MM' THEN v IN ('"09:00"'::jsonb,'"10:30"'::jsonb,'"12:00"'::jsonb)
 WHEN expected_code='AUX-PSI-FAMILIA' AND k='Posición familiar expresada' THEN v IN ('"Conformidad expresada"'::jsonb,'"Discrepancia expresada"'::jsonb,'"Sin opinión recabada"'::jsonb)
 ELSE v IN ('"DEMO · Ejemplo A"'::jsonb,'"DEMO · Ejemplo B"'::jsonb,'"DEMO · Ejemplo C"'::jsonb) END));
END
$complete$;
CREATE OR REPLACE FUNCTION orienta.capturar_contexto_informe() RETURNS trigger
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
   'centro_revision',cc.revision,'profesional_nombre',pp.nombre,
   'profesional_cargo',pp.cargo,'profesional_revision',pp.revision,
   'capturado',NEW.modificado,'origen','creacion','informe_previo',previo)
 FROM orienta.alumnado a
 JOIN orienta.matriculas m ON m.alumno_id=a.id AND m.curso_id=NEW.curso_id
 JOIN orienta.grupos g ON g.id=m.grupo_id AND g.curso_id=m.curso_id
 JOIN orienta.cursos_academicos c ON c.id=m.curso_id
 JOIN orienta.usuarios u ON u.id=NEW.autor_id
 LEFT JOIN orienta.centro_config cc ON cc.id=1
 LEFT JOIN orienta.perfil_profesional pp ON pp.usuario_id=u.id
 WHERE a.id=NEW.alumno_id AND (NEW.titulo NOT IN ('DEMO · Preinforme psicopedagógico — borrador auxiliar','DEMO · Informe psicopedagógico con propuesta — borrador auxiliar','DEMO · Informe psicopedagógico con dictamen — borrador auxiliar','DEMO · Actualización psicopedagógica — borrador auxiliar','DEMO · Acta de información familiar — ficha auxiliar') OR g.ensenanza IN ('ESO','BACH'));
 IF NEW.titulo IN ('DEMO · Preinforme psicopedagógico — borrador auxiliar','DEMO · Informe psicopedagógico con propuesta — borrador auxiliar','DEMO · Informe psicopedagógico con dictamen — borrador auxiliar','DEMO · Actualización psicopedagógica — borrador auxiliar','DEMO · Acta de información familiar — ficha auxiliar') AND NOT FOUND THEN
   RAISE EXCEPTION 'Matrícula auxiliar no compatible' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END
$snapshot$;
COMMIT;

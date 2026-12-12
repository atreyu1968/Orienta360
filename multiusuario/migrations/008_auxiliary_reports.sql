-- DEMO: propietario, después de 007, servicio detenido y copia verificada.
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
COMMIT;

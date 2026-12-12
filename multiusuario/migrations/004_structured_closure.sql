-- DEMO: ejecutar como propietario tras 003, servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes IN ACCESS EXCLUSIVE MODE;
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
 WHERE v NOT IN ('"DEMO · Ejemplo A"'::jsonb,'"DEMO · Ejemplo B"'::jsonb,'"DEMO · Ejemplo C"'::jsonb));
END
$complete$;
CREATE OR REPLACE FUNCTION orienta.proteger_informe_revisado() RETURNS trigger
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
COMMIT;

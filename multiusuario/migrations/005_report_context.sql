-- DEMO: propietario, después de 004, servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes IN ACCESS EXCLUSIVE MODE;
-- Instantánea académica al crear el informe; independiente de sus revisiones.
CREATE TABLE informe_contexto (
 informe_id bigint PRIMARY KEY REFERENCES informes(id),
 datos jsonb NOT NULL CHECK(jsonb_typeof(datos)='object')
);
CREATE FUNCTION orienta.capturar_contexto_informe() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,orienta AS $snapshot$
BEGIN
 INSERT INTO orienta.informe_contexto(informe_id,datos)
 SELECT NEW.id,jsonb_build_object(
   'cial',a.cial,'nombre',a.nombre,'apellidos',a.apellidos,
   'curso_inicio',c.inicio,'curso_fin',c.fin,
   'ensenanza',g.ensenanza,'nivel',g.nivel,'grupo',g.codigo,
   'grupo_id',g.id,'autor',u.login,'centro',NULL::text,
   'capturado',NEW.modificado,'origen','creacion')
 FROM orienta.alumnado a
 JOIN orienta.matriculas m ON m.alumno_id=a.id AND m.curso_id=NEW.curso_id
 JOIN orienta.grupos g ON g.id=m.grupo_id AND g.curso_id=m.curso_id
 JOIN orienta.cursos_academicos c ON c.id=m.curso_id
 JOIN orienta.usuarios u ON u.id=NEW.autor_id
 WHERE a.id=NEW.alumno_id;
 RETURN NEW;
END
$snapshot$;
REVOKE ALL ON FUNCTION orienta.capturar_contexto_informe() FROM PUBLIC;
CREATE TRIGGER capturar_contexto AFTER INSERT ON orienta.informes
 FOR EACH ROW EXECUTE FUNCTION orienta.capturar_contexto_informe();

-- No rellenar informes preexistentes con la matrícula actual: sería inexacto.
DO $migration$
DECLARE app_role text;
DECLARE n integer;
BEGIN
 SELECT count(*),min(r.rolname::text) INTO n,app_role FROM pg_roles r
 WHERE r.rolname ~ '^orienta_demo_[0-9a-f]{16}$'
 AND has_schema_privilege(r.oid,'orienta','USAGE')
 AND has_table_privilege(r.oid,'orienta.informes','UPDATE')
 AND NOT r.rolsuper AND NOT r.rolcreaterole AND NOT r.rolcreatedb;
 IF n<>1 THEN RAISE EXCEPTION 'Rol técnico no identificado de forma inequívoca'; END IF;
 EXECUTE format('GRANT SELECT ON orienta.informe_contexto TO %I',app_role);
END
$migration$;
COMMIT;

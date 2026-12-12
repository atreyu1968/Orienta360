-- DEMO. Solo propietario, con servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes,orienta.matriculas,orienta.auditoria IN ACCESS EXCLUSIVE MODE;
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

-- Las revisiones anteriores no conservadas no pueden reconstruirse.
INSERT INTO orienta.informe_versiones(informe_id,revision,titulo,contenido,estado,fecha,origen)
 SELECT id,revision,titulo,contenido,estado,modificado,'migracion' FROM orienta.informes;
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
 EXECUTE format('GRANT SELECT ON orienta.informe_versiones TO %I',app_role);
 EXECUTE format('GRANT UPDATE (alumno_id) ON orienta.matriculas TO %I',app_role);
 EXECUTE format('GRANT INSERT (alumno_id,curso_id,autor_id,titulo) ON orienta.informes TO %I',app_role);
 EXECUTE format('GRANT USAGE ON SEQUENCE orienta.informes_id_seq TO %I',app_role);
END
$migration$;
COMMIT;

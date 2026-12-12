-- DEMO: ejecutar como propietario, tras 002, con servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes IN ACCESS EXCLUSIVE MODE;
CREATE FUNCTION orienta.proteger_informe_revisado() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog,orienta AS $close$
BEGIN
 IF OLD.estado='revisado' THEN
   RAISE EXCEPTION 'Informe revisado: modificación no permitida' USING ERRCODE='23514';
 END IF;
 IF TG_OP='DELETE' THEN
   RETURN OLD;
 END IF;
 IF NEW.estado='revisado' AND (NEW.contenido NOT IN ('{"demo":"A"}'::jsonb,'{"demo":"B"}'::jsonb,'{"demo":"C"}'::jsonb)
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
COMMIT;

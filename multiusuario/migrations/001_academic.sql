-- Migración DEMO desde esquema anterior a grupos y matrículas.
-- Ejecutar únicamente por propietario, con servicio detenido y copia verificada.
-- No ejecutar sobre la base SQLite individual ni sobre datos reales.
BEGIN;
SET LOCAL search_path TO orienta, pg_catalog;
SET LOCAL lock_timeout = '5s';
LOCK TABLE orienta.usuarios, orienta.terminales, orienta.sesiones,
 orienta.cursos_academicos, orienta.alumnado, orienta.acceso_expediente,
 orienta.informes, orienta.auditoria IN ACCESS EXCLUSIVE MODE;
DO $migration$
BEGIN
 IF to_regclass('orienta.grupos') IS NOT NULL
 OR to_regclass('orienta.matriculas') IS NOT NULL
 OR to_regclass('orienta.movimientos_matricula') IS NOT NULL
 OR EXISTS (SELECT 1 FROM information_schema.columns
   WHERE table_schema='orienta' AND table_name='auditoria'
   AND column_name IN ('alumno_id','grupo_id')) THEN
   RAISE EXCEPTION 'Esquema no corresponde a la versión inicial; no modificar';
 END IF;
END
$migration$;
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
ALTER TABLE orienta.auditoria
 ADD COLUMN alumno_id bigint REFERENCES orienta.alumnado(id),
 ADD COLUMN grupo_id bigint REFERENCES orienta.grupos(id);
-- Ajustar únicamente el rol técnico de esta instancia, nunca otros roles.
-- Se exige identificación inequívoca antes de ejecutar la migración.
DO $migration$
DECLARE app_role text;
DECLARE n integer;
BEGIN
 SELECT count(*), min(r.rolname) INTO n,app_role
 FROM pg_roles r
 WHERE r.rolname ~ '^orienta_demo_[0-9a-f]{16}$'
   AND has_schema_privilege(r.oid,'orienta','USAGE')
   AND has_table_privilege(r.oid,'orienta.informes','UPDATE')
   AND NOT r.rolsuper AND NOT r.rolcreaterole AND NOT r.rolcreatedb;
 IF n<>1 THEN
   RAISE EXCEPTION 'No se ha identificado un único rol técnico de esta instancia';
 END IF;
 EXECUTE format('GRANT SELECT ON orienta.grupos, orienta.matriculas, orienta.movimientos_matricula TO %I',app_role);
 EXECUTE format('GRANT UPDATE (id) ON orienta.cursos_academicos TO %I',app_role);
END
$migration$;
COMMIT;

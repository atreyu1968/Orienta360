-- DEMO: propietario, tras 005, servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes IN ACCESS EXCLUSIVE MODE;
-- Configuración institucional y perfiles profesionales ficticios.
CREATE TABLE centro_config (
 id integer PRIMARY KEY CHECK(id=1),
 denominacion text NOT NULL CHECK(denominacion LIKE 'FICTICIO %' AND length(denominacion) BETWEEN 10 AND 160),
 codigo text NOT NULL CHECK(codigo ~ '^DEMO-[0-9]{4,8}$'),
 municipio text NOT NULL CHECK(municipio LIKE 'FICTICIO %' AND length(municipio) BETWEEN 10 AND 100),
 eoep text NOT NULL CHECK(eoep='' OR (eoep LIKE 'FICTICIO %' AND length(eoep) BETWEEN 10 AND 100)),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0)
);
CREATE TABLE perfil_profesional (
 usuario_id bigint PRIMARY KEY REFERENCES usuarios(id),
 nombre text NOT NULL CHECK(nombre LIKE 'FICTICIO %' AND length(nombre) BETWEEN 10 AND 160),
 cargo text NOT NULL CHECK(cargo IN ('Orientador/a','Jefatura del Departamento de Orientación')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0)
);
CREATE OR REPLACE FUNCTION orienta.capturar_contexto_informe() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,orienta AS $snapshot$
BEGIN
 INSERT INTO orienta.informe_contexto(informe_id,datos)
 SELECT NEW.id,jsonb_build_object(
   'cial',a.cial,'nombre',a.nombre,'apellidos',a.apellidos,
   'curso_inicio',c.inicio,'curso_fin',c.fin,
   'ensenanza',g.ensenanza,'nivel',g.nivel,'grupo',g.codigo,
   'grupo_id',g.id,'autor',u.login,'centro',cc.denominacion,
   'centro_codigo',cc.codigo,'municipio',cc.municipio,'eoep',cc.eoep,
   'centro_revision',cc.revision,'profesional_nombre',pp.nombre,
   'profesional_cargo',pp.cargo,'profesional_revision',pp.revision,
   'capturado',NEW.modificado,'origen','creacion')
 FROM orienta.alumnado a
 JOIN orienta.matriculas m ON m.alumno_id=a.id AND m.curso_id=NEW.curso_id
 JOIN orienta.grupos g ON g.id=m.grupo_id AND g.curso_id=m.curso_id
 JOIN orienta.cursos_academicos c ON c.id=m.curso_id
 JOIN orienta.usuarios u ON u.id=NEW.autor_id
 LEFT JOIN orienta.centro_config cc ON cc.id=1
 LEFT JOIN orienta.perfil_profesional pp ON pp.usuario_id=u.id
 WHERE a.id=NEW.alumno_id;
 RETURN NEW;
END
$snapshot$;
COMMIT;

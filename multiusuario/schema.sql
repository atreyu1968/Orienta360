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
 codigo text NOT NULL CHECK(codigo ~ '^[A-Z0-9][A-Z0-9_-]{0,19}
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
CREATE TABLE auditoria (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 fecha timestamptz NOT NULL DEFAULT now(),
 usuario_id bigint REFERENCES usuarios(id),
 terminal_id uuid REFERENCES terminales(id),
 accion text NOT NULL,
 informe_id bigint REFERENCES informes(id)
);
-- El servicio deberá ejecutar autorización, actualización optimista y auditoría
-- dentro de la misma transacción; no exponer estas tablas a los terminales.
COMMIT;
),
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
CREATE TABLE auditoria (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 fecha timestamptz NOT NULL DEFAULT now(),
 usuario_id bigint REFERENCES usuarios(id),
 terminal_id uuid REFERENCES terminales(id),
 accion text NOT NULL,
 informe_id bigint REFERENCES informes(id)
);
-- El servicio deberá ejecutar autorización, actualización optimista y auditoría
-- dentro de la misma transacción; no exponer estas tablas a los terminales.
COMMIT;

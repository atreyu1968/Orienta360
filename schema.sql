-- Orienta360 0.3. Esquema de pruebas: exclusivamente datos ficticios.
-- Abrir únicamente mediante SQLCipher, con PRAGMA foreign_keys=ON.
CREATE TABLE IF NOT EXISTS cursos_academicos (
 id INTEGER PRIMARY KEY,
 inicio INTEGER NOT NULL UNIQUE CHECK(inicio BETWEEN 1900 AND 2200),
 fin INTEGER NOT NULL CHECK(fin=inicio+1),
 estado TEXT NOT NULL DEFAULT 'planificado' CHECK(estado IN ('planificado','activo','cerrado'))
);
CREATE UNIQUE INDEX IF NOT EXISTS curso_activo ON cursos_academicos(estado) WHERE estado='activo';
CREATE TABLE IF NOT EXISTS ensenanzas (
 id INTEGER PRIMARY KEY,
 etapa TEXT NOT NULL CHECK(etapa IN ('ESO','BACH','FPB','FPGM','FPGS','OTRA')),
 codigo TEXT NOT NULL UNIQUE,
 nombre TEXT NOT NULL,
 familia_profesional TEXT
);
CREATE TABLE IF NOT EXISTS grupos (
 id INTEGER PRIMARY KEY,
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 ensenanza_id INTEGER NOT NULL REFERENCES ensenanzas(id),
 nivel INTEGER NOT NULL CHECK(nivel BETWEEN 1 AND 10),
 nombre TEXT NOT NULL,
 turno TEXT NOT NULL DEFAULT 'manana' CHECK(turno IN ('manana','tarde','noche','otro')),
 programa TEXT NOT NULL DEFAULT '',
 modalidad TEXT NOT NULL DEFAULT '',
 UNIQUE(curso_id,ensenanza_id,nivel,nombre,turno,programa,modalidad),
 UNIQUE(id,curso_id)
);
CREATE TABLE IF NOT EXISTS alumnado (
 id INTEGER PRIMARY KEY,
 cial TEXT UNIQUE CHECK(cial IS NULL OR (length(cial)=10 AND cial GLOB '[A-Z][0-9][0-9][A-Z][0-9][0-9][0-9][0-9][0-9][A-Z]')),
 nombre TEXT NOT NULL CHECK(length(trim(nombre))>0),
 apellidos TEXT NOT NULL CHECK(length(trim(apellidos))>0)
);
CREATE TABLE IF NOT EXISTS matriculas (
 id INTEGER PRIMARY KEY,
 alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 grupo_id INTEGER NOT NULL,
 fecha_alta TEXT NOT NULL CHECK(date(fecha_alta,'+0 days') IS NOT NULL AND date(fecha_alta,'+0 days')=fecha_alta),
 fecha_baja TEXT CHECK(fecha_baja IS NULL OR (date(fecha_baja,'+0 days') IS NOT NULL AND date(fecha_baja,'+0 days')=fecha_baja AND fecha_baja>=fecha_alta)),
 FOREIGN KEY(grupo_id,curso_id) REFERENCES grupos(id,curso_id),
 UNIQUE(alumno_id,grupo_id,fecha_alta),
 UNIQUE(id,alumno_id,curso_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS matricula_grupo_vigente ON matriculas(alumno_id,grupo_id) WHERE fecha_baja IS NULL;
CREATE TABLE IF NOT EXISTS intervenciones (
 id INTEGER PRIMARY KEY,
 alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id),
 matricula_id INTEGER,
 fecha TEXT NOT NULL CHECK(date(fecha,'+0 days') IS NOT NULL AND date(fecha,'+0 days')=fecha),
 categoria TEXT NOT NULL,
 estado TEXT NOT NULL DEFAULT 'borrador' CHECK(estado IN ('borrador','abierta','cerrada')),
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id)
);
CREATE INDEX IF NOT EXISTS historial_alumno ON intervenciones(alumno_id,fecha);
CREATE INDEX IF NOT EXISTS matriculas_curso ON matriculas(curso_id,grupo_id,alumno_id);

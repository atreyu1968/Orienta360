-- DEMO: propietario tras 008, servicio detenido y copia verificada.
BEGIN;
SET LOCAL search_path TO orienta,pg_catalog;
SET LOCAL lock_timeout='5s';
LOCK TABLE orienta.informes,orienta.centro_config IN ACCESS EXCLUSIVE MODE;
ALTER TABLE orienta.centro_config ADD COLUMN logo_gobierno bytea CHECK(logo_gobierno IS NULL OR octet_length(logo_gobierno) BETWEEN 1 AND 65536);
ALTER TABLE orienta.centro_config ADD COLUMN logo_centro bytea CHECK(logo_centro IS NULL OR octet_length(logo_centro) BETWEEN 1 AND 65536);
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
   'centro_revision',cc.revision,
   'logo_gobierno',replace(encode(cc.logo_gobierno,'base64'),chr(10),''),
   'logo_gobierno_sha256',encode(sha256(cc.logo_gobierno),'hex'),
   'logo_centro',replace(encode(cc.logo_centro,'base64'),chr(10),''),
   'logo_centro_sha256',encode(sha256(cc.logo_centro),'hex'),'profesional_nombre',pp.nombre,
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

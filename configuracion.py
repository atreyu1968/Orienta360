"""Configuración y valoración educativa auxiliar. Solo demostración sintética."""
from datetime import date
import json
import re
from expediente import clean,iso
from solicitudes import student_demo,active_enrolment
TABLES=("centro_demo","perfil_alumno_demo","competencias_demo","referentes_demo")
COMPETENCIAS=("CCL","CP","STEM","CD","CPSAA","CC","CE","CCEC")
LEVELS=("PA","AD","MA","EX")
DDL=(
"""CREATE TABLE IF NOT EXISTS centro_demo (
 id INTEGER PRIMARY KEY CHECK(id=1), denominacion TEXT NOT NULL, codigo TEXT NOT NULL,
 municipio TEXT NOT NULL, eoep TEXT NOT NULL, profesional TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS perfil_alumno_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL UNIQUE REFERENCES alumnado(id),
 apellido1 TEXT NOT NULL, apellido2 TEXT NOT NULL, nacimiento TEXT)""",
"""CREATE TABLE IF NOT EXISTS competencias_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id), matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, niveles TEXT NOT NULL, observacion TEXT NOT NULL,
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"""CREATE TABLE IF NOT EXISTS referentes_demo (
 id INTEGER PRIMARY KEY, alumno_id INTEGER NOT NULL REFERENCES alumnado(id),
 curso_id INTEGER NOT NULL REFERENCES cursos_academicos(id), matricula_id INTEGER NOT NULL,
 fecha TEXT NOT NULL, materia TEXT NOT NULL, referente TEXT NOT NULL, evidencia TEXT NOT NULL,
 FOREIGN KEY(matricula_id,alumno_id,curso_id) REFERENCES matriculas(id,alumno_id,curso_id))""",
"CREATE INDEX IF NOT EXISTS comp_alumno ON competencias_demo(alumno_id,curso_id,fecha)",
"CREATE INDEX IF NOT EXISTS ref_alumno ON referentes_demo(alumno_id,curso_id,fecha)"
)
def install(db):
    for sql in DDL:
        db.execute(sql)
def centre(db):
    row=db.execute("SELECT denominacion,codigo,municipio,eoep,profesional FROM centro_demo WHERE id=1").fetchone()
    return row or ("IES FICTICIO","DEMO-001","","EOEP FICTICIO","FICTICIO PROFESIONAL")
def save_centre(db,name,code,town,eoep,professional):
    name,code,town,eoep,professional=(clean(v,150) for v in (name,code,town,eoep,professional))
    if not name.startswith("IES FICTICIO") or not re.fullmatch(r"DEMO-[0-9]{3}",code) or not eoep.startswith("EOEP FICTICIO") or not professional.startswith("FICTICIO "):
        raise ValueError("Solo configuración ficticia: IES FICTICIO, DEMO-000, EOEP FICTICIO y FICTICIO PROFESIONAL.")
    with db:
        db.execute("""INSERT INTO centro_demo VALUES (1,?,?,?,?,?)
          ON CONFLICT(id) DO UPDATE SET denominacion=excluded.denominacion,codigo=excluded.codigo,
          municipio=excluded.municipio,eoep=excluded.eoep,profesional=excluded.profesional""",(name,code,town,eoep,professional))
def profile(db,aid):
    student_demo(db,aid)
    row=db.execute("SELECT apellido1,apellido2,nacimiento FROM perfil_alumno_demo WHERE alumno_id=?",(aid,)).fetchone()
    return row or ("PRUEBA","",None)
def save_profile(db,aid,surname1,surname2,birth):
    student_demo(db,aid)
    surname1,surname2=clean(surname1,100,True),clean(surname2,100)
    expected=db.execute("SELECT apellidos FROM alumnado WHERE id=?",(aid,)).fetchone()[0]
    if " ".join(x for x in (surname1,surname2) if x)!=expected:
        raise ValueError("Los apellidos diferenciados deben coincidir con la identificación existente.")
    if birth:
        iso(birth)
        if not date(1900,1,1)<=date.fromisoformat(birth)<=date.today():
            raise ValueError("Fecha de nacimiento no válida.")
    with db:
        db.execute("""INSERT INTO perfil_alumno_demo(alumno_id,apellido1,apellido2,nacimiento) VALUES (?,?,?,?)
          ON CONFLICT(alumno_id) DO UPDATE SET apellido1=excluded.apellido1,apellido2=excluded.apellido2,nacimiento=excluded.nacimiento""",
          (aid,surname1,surname2,birth or None))
def age_at(birth,day):
    if not birth:
        return None
    b,d=date.fromisoformat(iso(birth)),date.fromisoformat(iso(day))
    if d<b:
        raise ValueError("Fecha anterior al nacimiento.")
    return d.year-b.year-((d.month,d.day)<(b.month,b.day))
def eso_enrolment(db,aid,course,day):
    mid=active_enrolment(db,aid,course,day)
    stage=db.execute("""SELECT e.etapa FROM matriculas m JOIN grupos g ON g.id=m.grupo_id
      JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.id=?""",(mid,)).fetchone()[0]
    if stage!="ESO":
        raise ValueError("Esta ficha auxiliar está limitada a ESO; no sustituye los RA y CE de FP.")
    return mid
def add_competencies(db,aid,course,day,levels,note=""):
    if set(levels)!=set(COMPETENCIAS) or any(v not in LEVELS for v in levels.values()):
        raise ValueError("Seleccione expresamente los ocho niveles; no se calculan automáticamente.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=eso_enrolment(db,aid,course,day)
        return db.execute("""INSERT INTO competencias_demo(alumno_id,curso_id,matricula_id,fecha,niveles,observacion)
          VALUES (?,?,?,?,?,?)""",(aid,course,mid,day,json.dumps({k:levels[k] for k in COMPETENCIAS}),clean(note,2000))).lastrowid
def competencies(db,aid):
    return [(i,c,d,json.loads(n),o) for i,c,d,n,o in db.execute("""SELECT v.id,c.inicio||'-'||c.fin,v.fecha,v.niveles,v.observacion
      FROM competencias_demo v JOIN cursos_academicos c ON c.id=v.curso_id WHERE v.alumno_id=? ORDER BY v.fecha DESC,v.id DESC""",(aid,))]
def add_reference(db,aid,course,day,subject,reference,evidence):
    with db:
        db.execute("BEGIN IMMEDIATE")
        mid=eso_enrolment(db,aid,course,day)
        return db.execute("""INSERT INTO referentes_demo(alumno_id,curso_id,matricula_id,fecha,materia,referente,evidencia)
          VALUES (?,?,?,?,?,?,?)""",(aid,course,mid,day,clean(subject,120,True),clean(reference,1000,True),clean(evidence,2000,True))).lastrowid
def references(db,aid):
    return db.execute("""SELECT r.id,c.inicio||'-'||c.fin,r.fecha,r.materia,r.referente,r.evidencia
      FROM referentes_demo r JOIN cursos_academicos c ON c.id=r.curso_id WHERE r.alumno_id=? ORDER BY r.fecha DESC,r.id DESC""",(aid,)).fetchall()

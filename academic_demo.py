"""Modelo de demostración exclusivamente en memoria, con datos sintéticos."""
import csv
import io
import re
import sqlite3
from datetime import date
from pathlib import Path
from dataclasses import dataclass
from expediente import install as install_expediente
from solicitudes import install as install_solicitudes
from informes import install as install_informes
from configuracion import install as install_config
from diversidad import install as install_diversidad
from agenda import install as install_agenda
from institucional import install as install_institutional
from autenticacion import install as install_auth
from neae import install as install_neae
from protocolos import install as install_protocolos
from asistencia import install as install_asistencia
from vocacion import install as install_vocacion
from tutoria import install as install_tutoria

FIELDS = ("cial", "nombre", "apellidos")
MAX_ROWS = 5000
MAX_BYTES = 2_000_000
DEMO_CSV = "cial;nombre;apellidos\nZ00Z00002Z;FICTICIO DOS;PRUEBA\nZ00Z00003Z;FICTICIO TRES;PRUEBA\n"

def open_demo():
    db = sqlite3.connect(":memory:")
    initialise_demo(db)
    return db

def initialise_demo(db):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
    install_expediente(db)
    install_solicitudes(db)
    install_informes(db)
    install_config(db)
    install_diversidad(db)
    install_agenda(db)
    install_institutional(db)
    install_auth(db)
    install_neae(db)
    install_protocolos(db)
    install_asistencia(db)
    install_vocacion(db)
    install_tutoria(db)
    db.executescript("""
    INSERT INTO cursos_academicos VALUES (1,2026,2027,'activo'),(2,2027,2028,'planificado');
    INSERT INTO ensenanzas VALUES (1,'ESO','ESO','ESO',NULL),(2,'FPGM','GA','Gestión Administrativa','Administración y Gestión'),(3,'FPGS','AF','Administración y Finanzas','Administración y Gestión');
    INSERT INTO grupos(id,curso_id,ensenanza_id,nivel,nombre) VALUES
      (1,1,1,4,'A'),(2,1,2,1,'A'),(3,1,2,1,'B'),(4,1,3,2,'A'),(5,2,2,2,'A');
    INSERT INTO alumnado VALUES (1,'Z00Z00001Z','FICTICIO UNO','PRUEBA');
    INSERT INTO matriculas(id,alumno_id,curso_id,grupo_id,fecha_alta) VALUES (1,1,1,2,'2026-09-10');
    INSERT INTO intervenciones(id,alumno_id,curso_id,matricula_id,fecha,categoria) VALUES (1,1,1,1,'2026-10-10','Entrevista de demostración');
    """)
    db.commit()

def parse_csv(raw):
    if len(raw)>MAX_BYTES:
        raise ValueError("CSV demasiado grande.")
    try:
        text=raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Utilice CSV UTF-8.") from exc
    # Delimitador deducido exclusivamente de la cabecera.
    first=text.splitlines()[0] if text.splitlines() else ""
    delimiter=";" if ";" in first else ","
    reader=csv.DictReader(io.StringIO(text,newline=""),delimiter=delimiter,strict=True)
    if not reader.fieldnames or tuple(x.strip().lower() for x in reader.fieldnames)!=FIELDS:
        raise ValueError("Cabecera requerida, en orden: cial;nombre;apellidos")
    reader.fieldnames=FIELDS
    rows=[]
    for row in reader:
        if len(rows)>=MAX_ROWS:
            raise ValueError("Máximo 5000 filas.")
        if None in row or any(row[k] is None for k in FIELDS):
            raise ValueError(f"Fila {reader.line_num}: número de columnas incorrecto.")
        rows.append((reader.line_num,row["cial"].strip().upper(),
                     " ".join(row["nombre"].split())," ".join(row["apellidos"].split())))
    if not rows:
        raise ValueError("CSV vacío.")
    return rows

@dataclass(frozen=True)
class Decision:
    line: int
    cial: str
    nombre: str
    apellidos: str
    action: str
    reason: str
    alumno_id: int | None = None

def preview(db, rows, group_id, start):
    group=db.execute("SELECT g.curso_id,c.estado,c.inicio FROM grupos g JOIN cursos_academicos c ON c.id=g.curso_id WHERE g.id=?",(group_id,)).fetchone()
    if not group or group[1]=="cerrado":
        raise ValueError("Seleccione un grupo de un curso abierto.")
    if date.fromisoformat(start).isoformat()!=start:
        raise ValueError("Fecha ISO requerida.")
    if not date(group[2],9,1)<=date.fromisoformat(start)<=date(group[2]+1,8,31):
        raise ValueError("Fecha de matrícula fuera del curso (calendario administrativo de prueba).")
    seen=set()
    out=[]
    for line,cial,nombre,apellidos in rows:
        action,reason,aid="ERROR","",None
        if not re.fullmatch(r"[A-Z][0-9]{2}[A-Z][0-9]{5}[A-Z]",cial):
            reason="CIAL ausente o formato incorrecto."
        elif not (cial.startswith("Z00Z") and nombre.startswith("FICTICIO") and apellidos=="PRUEBA"):
            reason="Modo demostración: solo identificadores y nombres sintéticos de ejemplo."
        elif len(nombre)>100 or cial in seen:
            reason="Nombre demasiado largo o CIAL repetido en el archivo."
        else:
            student=db.execute("SELECT id,nombre,apellidos FROM alumnado WHERE cial=?",(cial,)).fetchone()
            if not student:
                action,reason="ALTA","Nuevo expediente y matrícula."
            else:
                aid=student[0]
                current=db.execute("SELECT grupo_id FROM matriculas WHERE alumno_id=? AND curso_id=? AND fecha_baja IS NULL",(aid,group[0])).fetchall()
                if (nombre.casefold(),apellidos.casefold())!=(student[1].casefold(),student[2].casefold()):
                    reason="Discrepancia de nombre: revisión manual."
                elif any(x[0]==group_id for x in current):
                    action,reason="SIN CAMBIOS","Matrícula existente."
                elif current:
                    reason="Matrícula en otro grupo: traslado explícito requerido."
                else:
                    action,reason="MATRÍCULA","Conservar expediente y añadir matrícula."
        seen.add(cial)
        out.append(Decision(line,cial,nombre,apellidos,action,reason,aid))
    return out

def apply_import(db,rows,group_id,start,approved):
    with db:
        db.execute("BEGIN IMMEDIATE")
        decisions=preview(db,rows,group_id,start)
        if decisions!=approved:
            raise ValueError("Cambios desde la vista previa; vuelva a revisar.")
        if any(d.action=="ERROR" for d in decisions):
            raise ValueError("Hay incidencias; no se ha importado ninguna fila.")
        course=db.execute("SELECT curso_id FROM grupos WHERE id=?",(group_id,)).fetchone()[0]
        total=0
        for d in decisions:
            if d.action=="SIN CAMBIOS":
                continue
            aid=d.alumno_id
            if d.action=="ALTA":
                aid=db.execute("INSERT INTO alumnado(cial,nombre,apellidos) VALUES (?,?,?)",(d.cial,d.nombre,d.apellidos)).lastrowid
            db.execute("INSERT INTO matriculas(alumno_id,curso_id,grupo_id,fecha_alta) VALUES (?,?,?,?)",(aid,course,group_id,start))
            total+=1
        return total

def group_list(db):
    return db.execute("""SELECT g.id, c.inicio||'-'||c.fin, e.nombre, g.nivel, g.nombre, g.turno
        FROM grupos g JOIN cursos_academicos c ON c.id=g.curso_id
        JOIN ensenanzas e ON e.id=g.ensenanza_id ORDER BY c.inicio,e.nombre,g.nivel,g.nombre""").fetchall()

def roster(db,group_id):
    return db.execute("""SELECT a.id,a.cial,a.nombre,a.apellidos,m.fecha_alta,m.fecha_baja
        FROM matriculas m JOIN alumnado a ON a.id=m.alumno_id WHERE m.grupo_id=?
        ORDER BY a.apellidos,a.nombre,m.fecha_alta""",(group_id,)).fetchall()

def history(db,aid):
    return db.execute("""SELECT c.inicio||'-'||c.fin,e.nombre,g.nivel,g.nombre,m.fecha_alta,m.fecha_baja
        FROM matriculas m JOIN grupos g ON g.id=m.grupo_id JOIN ensenanzas e ON e.id=g.ensenanza_id
        JOIN cursos_academicos c ON c.id=m.curso_id WHERE m.alumno_id=? ORDER BY m.fecha_alta""",(aid,)).fetchall()

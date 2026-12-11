"""Importación CSV DEMO: validar todo antes de escribir.
Solo CIAL ficticios y grupo previamente seleccionado. No admitir traslados implícitos.
"""
import csv
import io
import re
from enrollment_academic import assign_group,_lock_course

def parse_csv(raw):
    if not isinstance(raw,bytes) or len(raw)>262144:
        raise ValueError("CSV demasiado grande")
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),delimiter=";",strict=True)
    if next(reader,None)!=["cial"]:
        raise ValueError("Cabecera requerida: cial")
    items=[]
    seen=set()
    for line,row in enumerate(reader,start=2):
        if len(row)!=1 or not re.fullmatch(r"Z00Z[0-9]{5}[A-Z]",row[0].strip().upper()):
            raise ValueError(f"CIAL ficticio no válido en línea {line}")
        code=row[0].strip().upper()
        if code in seen:
            raise ValueError(f"CIAL repetido en línea {line}")
        seen.add(code)
        items.append(code)
        if len(items)>2000:
            raise ValueError("Máximo 2000 matrículas por importación")
    if not items:
        raise ValueError("CSV vacío")
    return tuple(items)

def import_group(conn,course_id,group_id,raw,preview=True):
    """Simulación sin escritura; la confirmación vuelve a validar en transacción."""
    codes=parse_csv(raw)
    with conn.transaction():
        if _lock_course(conn,course_id)!="activo":
            raise ValueError("Curso no activo")
        if not conn.execute("SELECT id FROM orienta.grupos WHERE id=%s AND curso_id=%s",(group_id,course_id)).fetchone():
            raise ValueError("Grupo no válido para el curso")
        # Orden determinista para reducir colisiones entre importaciones.
        # Bloqueo local administrativo: evita carreras al crear CIAL nuevos.
        if not preview:
            conn.execute("LOCK TABLE orienta.alumnado IN SHARE ROW EXCLUSIVE MODE")
        rows=conn.execute("""SELECT a.cial,a.id,m.grupo_id FROM orienta.alumnado a
            LEFT JOIN orienta.matriculas m ON m.alumno_id=a.id AND m.curso_id=%s
            WHERE a.cial=ANY(%s)""",(course_id,list(codes))).fetchall()
        found={r[0]:(r[1],r[2]) for r in rows}
        counts={"nuevos":0,"matricular":0,"existentes":0,"conflictos":0}
        for code in codes:
            if code not in found:
                counts["nuevos"]+=1
            elif found[code][1] is None:
                counts["matricular"]+=1
            elif found[code][1]==group_id:
                counts["existentes"]+=1
            else:
                counts["conflictos"]+=1
        if preview:
            return counts
        if counts["conflictos"]:
            raise ValueError("Existen matrículas en otro grupo; traslade explícitamente")
        for code in sorted(codes):
            if code in found:
                sid=found[code][0]
            else:
                sid=conn.execute("INSERT INTO orienta.alumnado(cial,nombre,apellidos) VALUES (%s,%s,'PRUEBA') RETURNING id",(code,"FICTICIO "+code)).fetchone()[0]
            assign_group(conn,sid,course_id,group_id)
        return counts

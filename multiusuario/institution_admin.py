"""Configuración local DEMO. Solo conexión administrativa, sin API remota."""
import re

CARGOS=("Orientador/a","Jefatura del Departamento de Orientación")

def _name(value,limit,optional=False):
    if optional and value=="":
        return value
    if not isinstance(value,str) or not 10<=len(value)<=limit or not value.startswith("FICTICIO ") or not value[9:].strip() or any(ord(c)<32 for c in value):
        raise ValueError("Solo identificaciones ficticias")
    return value

def _revision(value):
    if type(value) is not int or value<0:
        raise ValueError("Revisión incorrecta")

def get_centre(conn):
    row=conn.execute("SELECT denominacion,codigo,municipio,eoep,revision FROM orienta.centro_config WHERE id=1").fetchone()
    return dict(zip(("denominacion","codigo","municipio","eoep","revision"),row)) if row else None

def save_centre(conn,denominacion,codigo,municipio,eoep,expected):
    _revision(expected)
    _name(denominacion,160)
    _name(municipio,100)
    _name(eoep,100,True)
    if not isinstance(codigo,str) or not re.fullmatch(r"DEMO-[0-9]{4,8}",codigo):
        raise ValueError("Código DEMO requerido")
    with conn.transaction():
        if expected==0:
            row=conn.execute("""INSERT INTO orienta.centro_config(id,denominacion,codigo,municipio,eoep)
                VALUES (1,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING RETURNING revision""",
                (denominacion,codigo,municipio,eoep)).fetchone()
        else:
            row=conn.execute("""UPDATE orienta.centro_config SET denominacion=%s,codigo=%s,municipio=%s,
                eoep=%s,revision=revision+1 WHERE id=1 AND revision=%s RETURNING revision""",
                (denominacion,codigo,municipio,eoep,expected)).fetchone()
        if not row:
            raise ValueError("Configuración modificada; recargue")
        conn.execute("INSERT INTO orienta.auditoria(accion) VALUES ('CONFIGURACION_CENTRO_LOCAL')")
        return row[0]

def get_profile(conn,uid):
    row=conn.execute("SELECT nombre,cargo,revision FROM orienta.perfil_profesional WHERE usuario_id=%s",(uid,)).fetchone()
    return dict(zip(("nombre","cargo","revision"),row)) if row else None

def save_profile(conn,uid,nombre,cargo,expected):
    _revision(expected)
    _name(nombre,160)
    if cargo not in CARGOS:
        raise ValueError("Cargo no admitido")
    with conn.transaction():
        if not conn.execute("SELECT id FROM orienta.usuarios WHERE id=%s AND rol='orientador' AND activo FOR SHARE",(uid,)).fetchone():
            raise PermissionError("Profesional no disponible")
        if expected==0:
            row=conn.execute("""INSERT INTO orienta.perfil_profesional(usuario_id,nombre,cargo)
                VALUES (%s,%s,%s) ON CONFLICT(usuario_id) DO NOTHING RETURNING revision""",(uid,nombre,cargo)).fetchone()
        else:
            row=conn.execute("""UPDATE orienta.perfil_profesional SET nombre=%s,cargo=%s,revision=revision+1
                WHERE usuario_id=%s AND revision=%s RETURNING revision""",(nombre,cargo,uid,expected)).fetchone()
        if not row:
            raise ValueError("Ficha modificada; recargue")
        conn.execute("INSERT INTO orienta.auditoria(usuario_id,accion) VALUES (%s,'CONFIGURACION_PERFIL_LOCAL')",(uid,))
        return row[0]

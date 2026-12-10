"""Autenticación local de demostración. La clave SQLCipher sigue siendo independiente."""
import hashlib
import hmac
import secrets
import re
import time
from dataclasses import dataclass

TABLES=("usuarios_demo","sesiones_demo","auth_eventos_demo")
ITERATIONS=600_000
ROLES=("administrador","orientador")
DDL=(
"""CREATE TABLE IF NOT EXISTS usuarios_demo (
 id INTEGER PRIMARY KEY, login TEXT NOT NULL UNIQUE, rol TEXT NOT NULL CHECK(rol IN ('administrador','orientador')),
 salt BLOB NOT NULL, digest BLOB NOT NULL, iterations INTEGER NOT NULL,
 activo INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1)), fallos INTEGER NOT NULL DEFAULT 0,
 bloqueo_hasta INTEGER NOT NULL DEFAULT 0)""",
"""CREATE TABLE IF NOT EXISTS sesiones_demo (
 id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios_demo(id),
 token TEXT NOT NULL UNIQUE, apertura INTEGER NOT NULL, cierre INTEGER)""",
"""CREATE TABLE IF NOT EXISTS auth_eventos_demo (
 id INTEGER PRIMARY KEY, usuario_id INTEGER REFERENCES usuarios_demo(id),
 fecha INTEGER NOT NULL, evento TEXT NOT NULL)"""
)
@dataclass(frozen=True)
class Session:
    user_id:int
    login:str
    role:str
    token:str

def install(db):
    for sql in DDL:
        db.execute(sql)
def login_name(name):
    name=name.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,39}",name):
        raise ValueError("Usuario: entre 3 y 40 caracteres ASCII (letras, números, punto, guion).")
    return name
def secret_check(password):
    if not 16<=len(password)<=256 or password.isspace():
        raise ValueError("Utilice una frase de paso de 16 a 256 caracteres.")
def derive(password,salt,iterations=ITERATIONS):
    return hashlib.pbkdf2_hmac("sha256",password.encode("utf-8"),salt,iterations,dklen=32)
def credentials(password):
    secret_check(password)
    salt=secrets.token_bytes(32)
    return salt,derive(password,salt),ITERATIONS
def event(db,uid,kind,now=None):
    db.execute("INSERT INTO auth_eventos_demo(usuario_id,fecha,evento) VALUES (?,?,?)",
               (uid,int(time.time()) if now is None else now,kind))
def has_users(db):
    return bool(db.execute("SELECT 1 FROM usuarios_demo LIMIT 1").fetchone())
def bootstrap(db,name,password):
    name=login_name(name)
    salt,digest,rounds=credentials(password)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if has_users(db):
            raise ValueError("La inicialización solo se permite cuando no existen cuentas.")
        uid=db.execute("INSERT INTO usuarios_demo(login,rol,salt,digest,iterations) VALUES (?,'administrador',?,?,?)",
                      (name,salt,digest,rounds)).lastrowid
        event(db,uid,"ALTA_ADMIN_INICIAL")
        return uid
def authenticate(db,name,password):
    # Mensaje uniforme para usuarios inexistentes, desactivados, bloqueados o clave errónea.
    try:
        name=login_name(name)
    except ValueError:
        name=""
    if len(password)>256:
        password=""
    now=int(time.time())
    session=None
    with db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT id,login,rol,salt,digest,iterations,activo,fallos,bloqueo_hasta FROM usuarios_demo WHERE login=?",(name,)).fetchone()
        if row and row[5]==ITERATIONS:
            match=hmac.compare_digest(derive(password,row[3],row[5]),row[4])
        else:
            derive(password,b"\x00"*32)
            match=False
        if row and row[6] and row[8]<=now and match:
            uid,login,role=row[:3]
            token=secrets.token_hex(32)
            db.execute("UPDATE usuarios_demo SET fallos=0,bloqueo_hasta=0 WHERE id=?",(uid,))
            # Solo una sesión cooperativa por almacén; cerrar las que quedaron tras un fallo.
            db.execute("UPDATE sesiones_demo SET cierre=? WHERE cierre IS NULL",(now,))
            db.execute("INSERT INTO sesiones_demo(usuario_id,token,apertura) VALUES (?,?,?)",(uid,token,now))
            event(db,uid,"ACCESO_CORRECTO",now)
            session=Session(uid,login,role,token)
        else:
            uid=row[0] if row else None
            if row and row[6] and row[8]<=now:
                failures=(0 if row[8] else row[7])+1
                db.execute("UPDATE usuarios_demo SET fallos=?,bloqueo_hasta=? WHERE id=?",
                           (failures,now+300 if failures>=5 else 0,uid))
            event(db,uid,"ACCESO_RECHAZADO",now)
    return session
def require(db,session,admin=False):
    if not isinstance(session,Session):
        raise PermissionError("Sesión requerida.")
    row=db.execute("""SELECT u.login,u.rol,u.activo FROM sesiones_demo s JOIN usuarios_demo u ON u.id=s.usuario_id
      WHERE s.usuario_id=? AND s.token=? AND s.cierre IS NULL""",(session.user_id,session.token)).fetchone()
    if not row or not row[2] or row[:2]!=(session.login,session.role) or (admin and row[1]!="administrador"):
        raise PermissionError("Sesión o autorización no válida.")
def logout(db,session):
    with db:
        changed=db.execute("UPDATE sesiones_demo SET cierre=? WHERE usuario_id=? AND token=? AND cierre IS NULL",
                           (int(time.time()),session.user_id,session.token)).rowcount
        if changed:
            event(db,session.user_id,"CIERRE_SESION")
def users(db,session):
    require(db,session,True)
    return db.execute("SELECT id,login,rol,activo FROM usuarios_demo ORDER BY login").fetchall()
def add_user(db,session,name,password,role):
    name=login_name(name)
    if role not in ROLES:
        raise ValueError("Perfil incorrecto.")
    salt,digest,rounds=credentials(password)
    with db:
        db.execute("BEGIN IMMEDIATE")
        require(db,session,True)
        uid=db.execute("INSERT INTO usuarios_demo(login,rol,salt,digest,iterations) VALUES (?,?,?,?,?)",
                       (name,role,salt,digest,rounds)).lastrowid
        event(db,session.user_id,"ALTA_USUARIO:"+str(uid))
        return uid
def set_active(db,session,uid,active):
    with db:
        db.execute("BEGIN IMMEDIATE")
        require(db,session,True)
        if uid==session.user_id:
            raise ValueError("No puede desactivar ni modificar su propia cuenta.")
        if not db.execute("SELECT 1 FROM usuarios_demo WHERE id=?",(uid,)).fetchone():
            raise ValueError("Usuario inexistente.")
        db.execute("UPDATE usuarios_demo SET activo=?,fallos=0,bloqueo_hasta=0 WHERE id=?",(int(bool(active)),uid))
        if not active:
            db.execute("UPDATE sesiones_demo SET cierre=? WHERE usuario_id=? AND cierre IS NULL",(int(time.time()),uid))
        event(db,session.user_id,("ACTIVAR:" if active else "DESACTIVAR:")+str(uid))
def change_password(db,session,old,new):
    salt,digest,rounds=credentials(new)
    with db:
        db.execute("BEGIN IMMEDIATE")
        require(db,session)
        row=db.execute("SELECT salt,digest,iterations FROM usuarios_demo WHERE id=?",(session.user_id,)).fetchone()
        if len(old)>256 or row[2]!=ITERATIONS or not hmac.compare_digest(derive(old,row[0],row[2]),row[1]):
            raise PermissionError("Credencial actual incorrecta.")
        db.execute("UPDATE usuarios_demo SET salt=?,digest=?,iterations=? WHERE id=?",(salt,digest,rounds,session.user_id))
        event(db,session.user_id,"CAMBIO_CLAVE")

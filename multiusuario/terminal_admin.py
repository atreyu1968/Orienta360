"""Administración local de terminales DEMO, con cuenta de propietario.
No exponer estas funciones al servicio HTTP ni a terminales remotos.
"""
import uuid

def list_terminals(conn):
    return conn.execute("""SELECT id,nombre,autorizado FROM orienta.terminales
        ORDER BY nombre,id""").fetchall()

def revoke_terminal(conn,identity):
    identity=uuid.UUID(str(identity))
    with conn.transaction():
        row=conn.execute("""UPDATE orienta.terminales SET autorizado=false
            WHERE id=%s AND autorizado RETURNING id""",(identity,)).fetchone()
        if not row:
            return False
        # authorize() y start_session() verifican autorizado en cada operación.
        # No bloquear filas de sesiones aquí: evita inversión de orden de bloqueos.
        # No existe reactivación de una identidad revocada; generar otra identidad.
        conn.execute("""INSERT INTO orienta.auditoria(terminal_id,accion)
            VALUES (%s,'REVOCACION_TERMINAL_LOCAL')""",(identity,))
        return True

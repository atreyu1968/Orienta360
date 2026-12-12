from branding import SLOTS,checked_png

def get_branding(conn):
    row=conn.execute("SELECT logo_gobierno,logo_centro,revision FROM orienta.centro_config WHERE id=1").fetchone()
    if row is None:
        raise ValueError("Configure primero el centro")
    return dict(zip((*SLOTS,"revision"),row))

def save_branding(conn,logos,expected):
    if set(logos)!=set(SLOTS) or type(expected) is not int or expected<1:
        raise ValueError("Configuración incompatible")
    for value in logos.values():
        if value is not None:
            checked_png(value)
    with conn.transaction():
        row=conn.execute("""UPDATE orienta.centro_config SET logo_gobierno=%s,logo_centro=%s,
            revision=revision+1 WHERE id=1 AND revision=%s RETURNING revision""",
            (logos["gobierno"],logos["centro"],expected)).fetchone()
        if row is None:
            raise ValueError("Configuración modificada; recargue")
        conn.execute("INSERT INTO orienta.auditoria(accion) VALUES ('CONFIGURACION_LOGOTIPOS_LOCAL')")
        return row[0]

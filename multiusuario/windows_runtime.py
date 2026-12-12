"""Arranque local del servidor DEMO mediante credenciales DPAPI.
El instalador debe preparar un directorio Runtime con ACL de servicio.
Nunca copiar ca.key, users.dpapi ni postgres-owner.dpapi a Runtime.
"""
import os
from pathlib import Path
import ssl
import psycopg
from psycopg.conninfo import conninfo_to_dict
from windows_bootstrap import dpapi
from server import Server,Handler
from network_policy import load_policy,validate_certificate

def create_server(runtime):
    runtime=Path(runtime)
    dsn=dpapi((runtime/"service.dpapi").read_bytes(),True).decode()
    params=conninfo_to_dict(dsn)
    if params.get("host")!="127.0.0.1" or params.get("port")!="55432" or params.get("dbname")!="orienta360" or not params.get("user","").startswith("orienta_demo_"):
        raise ValueError("Configuración de base de datos no autorizada")
    with psycopg.connect(dsn,autocommit=True) as db:
        if db.execute("SELECT rolsuper FROM pg_roles WHERE rolname=current_user").fetchone()[0]:
            raise PermissionError("Cuenta superusuario no permitida")
    policy=load_policy(runtime/"network.json")
    validate_certificate(policy,(runtime/"server.pem").read_bytes())
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(str(runtime/"server.pem"),str(runtime/"server.key"))
    context.load_verify_locations(cafile=str(runtime/"ca.pem"))
    context.verify_mode=ssl.CERT_REQUIRED
    # Sin política explícita se mantiene loopback. Nunca escuchar en comodín.
    server=Server((policy.bind,8443),Handler)
    server.network_policy=policy
    server.dsn=dsn
    try:
        server.socket=context.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
    except BaseException:
        server.server_close()
        raise
    return server

def main():
    if os.name!="nt":
        return 1
    try:
        with create_server(Path(os.environ["ProgramData"])/"Orienta360-Server-DEMO"/"Runtime") as server:
            server.serve_forever()
        return 0
    except Exception:
        print("Servicio DEMO no disponible. Revisar configuración local.")
        return 1

if __name__=="__main__":
    raise SystemExit(main())

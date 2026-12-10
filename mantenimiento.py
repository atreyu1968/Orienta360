"""Operaciones gráficas/CLI de mantenimiento de demostración.
Las copias de recuperación conservan la clave del almacén, no la contraseña individual.
"""
from pathlib import Path
from autenticacion import has_users,authenticate,require,logout,event
from secure_demo import copy_checked
def admin_authorization(db,name,password,operation):
    if not has_users(db):
        raise PermissionError("Inicialice primero una cuenta administradora.")
    session=authenticate(db,name,password)
    if session is None:
        raise PermissionError("Credenciales o autorización incorrectas.")
    try:
        require(db,session,True)
        with db:
            event(db,session.user_id,operation)
    finally:
        logout(db,session)
def maintenance(source,destination,secret,name,password,restore=False):
    """Autorización sobre la copia provisional para restaurar; nunca cambia el origen.
    En recuperación la limitación de intentos reside en la copia, no en el original.
    """
    operation="RESTAURACION_DEMO" if restore else "COPIA_DEMO"
    return copy_checked(Path(source),Path(destination),secret,
       authorize=lambda db:admin_authorization(db,name,password,operation),
       authorize_stage=restore)

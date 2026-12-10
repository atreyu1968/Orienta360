"""Administración local por consola; las claves nunca son argumentos."""
import getpass
from autenticacion import bootstrap,has_users,authenticate,users,add_user,set_active,change_password,logout,ROLES

def new_secret():
    a=getpass.getpass("Nueva frase de paso individual (16–256 caracteres): ")
    if a!=getpass.getpass("Repítala: "):
        raise ValueError("Las frases no coinciden.")
    return a

def login(db):
    if not has_users(db):
        print("Inicialización: cree la primera cuenta administradora de prueba.")
        bootstrap(db,input("Usuario de prueba: "),new_secret())
    for _ in range(3):
        session=authenticate(db,input("Usuario: "),getpass.getpass("Frase de paso individual: "))
        if session:
            return session
        print("Acceso rechazado. Compruebe las credenciales o el bloqueo temporal.")
    raise PermissionError("No se ha autenticado.")

def manage(db,session):
    print("Administración local de cuentas ficticias.")
    while True:
        rows=users(db,session)
        for uid,name,role,active in rows:
            print(uid,name,role,"activa" if active else "desactivada")
        choice=input("1 Alta | 2 Activar | 3 Desactivar | 0 Salir: ").strip()
        if choice=="0":
            return
        try:
            if choice=="1":
                name=input("Usuario de prueba: ")
                role=input("Perfil (administrador/orientador): ").strip()
                add_user(db,session,name,new_secret(),role)
            elif choice in ("2","3"):
                set_active(db,session,int(input("ID de la cuenta: ")),choice=="2")
        except Exception as exc:
            print("Operación rechazada:",type(exc).__name__)

def change(db,session):
    change_password(db,session,getpass.getpass("Frase individual actual: "),new_secret())

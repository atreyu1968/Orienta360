"""Lanzador de almacenes de demostración cifrados. No admite expedientes reales."""
import argparse
import getpass
import os
from pathlib import Path
from secure_demo import exclusive, create, open_checked
from mantenimiento import maintenance
from autenticacion_cli import login, manage, change
from autenticacion import logout

def default_path():
    root=Path(os.environ.get("LOCALAPPDATA",Path.home()/".local"/"share"))
    return root/"Orienta360"/"demo"/"orienta-demo.db"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["crear","abrir","copia","restaurar","usuarios","cambiar-clave"])
    parser.add_argument("--archivo",type=Path,default=default_path())
    parser.add_argument("--destino",type=Path)
    args=parser.parse_args()
    path=args.archivo.expanduser().resolve()
    print("DEMO CIFRADA: exclusivamente datos ficticios. No utilizar expedientes reales.")
    if args.command in ("copia","restaurar") and not args.destino:
        parser.error("Indique --destino. Nunca se sobrescribe un archivo existente.")
    secret=getpass.getpass("Frase de paso (mínimo 16 caracteres): ")
    try:
        if args.command=="crear":
            if secret!=getpass.getpass("Repita la frase de paso: "):
                raise ValueError("Las frases no coinciden.")
            path.parent.mkdir(parents=True,exist_ok=True)
            with exclusive(path):
                create(path,secret)
            print("Almacén cifrado de demostración creado:",path)
        elif args.command in ("abrir","usuarios","cambiar-clave"):
            with exclusive(path):
                db=open_checked(path,secret)
                del secret
                session=None
                try:
                    session=login(db)
                    if args.command=="usuarios":
                        manage(db,session)
                    elif args.command=="cambiar-clave":
                        change(db,session)
                    else:
                        from orienta360 import main as desktop
                        desktop(db, idle_seconds=300,session=session)
                finally:
                    try:
                        if session is not None:
                            logout(db,session)
                    finally:
                        db.close()
            print("Sesión individual cerrada.")
        else:
            destination=args.destino.expanduser().resolve()
            destination.parent.mkdir(parents=True,exist_ok=True)
            maintenance(path,destination,secret,input("Usuario administrador: "),getpass.getpass("Frase individual: "),restore=args.command=="restaurar")
            print("Copia cifrada validada:",destination)
    except Exception as exc:
        # No imprimir excepciones del motor que pudieran incluir información sensible.
        print("Operación rechazada:",type(exc).__name__,". Compruebe la ruta, clave, bloqueo y dependencias.")
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())

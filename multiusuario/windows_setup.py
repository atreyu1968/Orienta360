"""Herramienta autónoma de instalación DEMO, para ejecución administrativa local."""
import ctypes
import os
from pathlib import Path
import sys
from windows_bootstrap import initialize, dpapi
from smoke_windows import smoke

def main():
    if os.name!="nt" or len(sys.argv)!=2:
        return 2
    command=sys.argv[1]
    if command not in ("self-test","initialize","smoke"):
        return 2
    try:
        if command=="self-test":
            original=os.urandom(32)
            encrypted=dpapi(original)
            if encrypted==original or dpapi(encrypted,True)!=original:
                raise RuntimeError("DPAPI")
        else:
            if not ctypes.windll.shell32.IsUserAnAdmin():
                raise PermissionError("Administrador requerido")
            root=Path(os.environ["ProgramData"])/"Orienta360-Server-DEMO"
            if command=="initialize":
                initialize(root)
            else:
                smoke(root)
        print("Operación DEMO completada:",command)
        return 0
    except Exception:
        print("Operación DEMO fallida:",command)
        return 1

if __name__=="__main__":
    raise SystemExit(main())

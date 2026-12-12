"""Herramienta autónoma de instalación DEMO, para ejecución administrativa local."""
import ctypes
import os
from pathlib import Path
import sys
from windows_bootstrap import initialize, dpapi
from smoke_windows import smoke

def main():
    if os.name!="nt" or len(sys.argv)<2:
        return 2
    command=sys.argv[1]
    if command not in ("self-test","initialize","smoke","admin","backup","prepare-lan") or len(sys.argv)!=(4 if command=="prepare-lan" else 2):
        return 2
    try:
        if command=="admin":
            if not ctypes.windll.shell32.IsUserAnAdmin():
                if not getattr(sys,"frozen",False):
                    return 2
                result=ctypes.windll.shell32.ShellExecuteW(None,"runas",sys.executable,"admin",str(Path(sys.executable).parent),1)
                return 0 if result>32 else 1
            from admin_wizard import main as admin_main
            return admin_main()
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
            elif command=="prepare-lan":
                from lan_prepare import prepare_lan
                prepare_lan(root,sys.argv[2],sys.argv[3])
            elif command=="backup":
                from backup_windows import create_backup
                create_backup(root)
            else:
                smoke(root)
        print("Operación DEMO completada:",command)
        return 0
    except Exception:
        print("Operación DEMO fallida:",command)
        return 1

if __name__=="__main__":
    raise SystemExit(main())

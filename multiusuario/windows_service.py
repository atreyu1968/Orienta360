"""Entrada del ejecutable Windows Orienta360Server.exe (DEMO).
Empaquetar con PyInstaller y pywin32. No ejecutar como aplicación interactiva.
"""
import os
from pathlib import Path
import threading
import servicemanager
import win32service
import win32serviceutil
from windows_runtime import create_server

class OrientaService(win32serviceutil.ServiceFramework):
    _svc_name_="Orienta360-Server-DEMO"
    _svc_display_name_="Orienta360 Server DEMO"
    _svc_description_="Servicio central local de Orienta360; solo datos sintéticos."

    def __init__(self,args):
        super().__init__(args)
        self.stopping=threading.Event()

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING,waitHint=15000)
        self.stopping.set()

    def SvcRun(self):
        # No anunciar RUNNING hasta verificar la base y abrir el socket TLS.
        self.ReportServiceStatus(win32service.SERVICE_START_PENDING,waitHint=30000)
        try:
            root=Path(os.environ["ProgramData"])/"Orienta360-Server-DEMO"
            with create_server(root/"Runtime") as server:
                server.timeout=0.5
                if not self.stopping.is_set():
                    self.ReportServiceStatus(win32service.SERVICE_RUNNING)
                while not self.stopping.is_set():
                    server.handle_request()
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING,waitHint=5000)
        except Exception:
            # No escribir excepciones que puedan contener secretos.
            servicemanager.LogErrorMsg("Orienta360 DEMO: fallo de inicialización o ejecución.")
            self.ReportServiceStatus(win32service.SERVICE_STOPPED,win32ExitCode=1066,svcExitCode=1)
            return
        self.ReportServiceStatus(win32service.SERVICE_STOPPED)

if __name__=="__main__":
    servicemanager.Initialize()
    servicemanager.PrepareToHostSingle(OrientaService)
    servicemanager.StartServiceCtrlDispatcher()

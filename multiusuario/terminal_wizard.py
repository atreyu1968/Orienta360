"""Asistente de incorporación Windows DEMO, por perfil de usuario.
No utilizar con datos reales. La clave PEM queda bajo ACL privada;
no se exporta ni se almacena la contraseña del orientador.
"""
import json
import os
import sys
import tempfile
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import win32api
import win32con
import win32security
import ntsecuritycon
from enrollment import create_request, fingerprint
from enrollment_exchange import export_request, import_response, load_public, server_url
from professional_desktop import open_desktop
from client import Client

def private_root(root=None):
    root=Path(root) if root is not None else Path(os.environ["LOCALAPPDATA"])/"Orienta360-Terminal-DEMO"
    token=win32security.OpenProcessToken(win32api.GetCurrentProcess(),win32con.TOKEN_QUERY)
    user=win32security.GetTokenInformation(token,win32security.TokenUser)[0]
    token.Close()
    system=win32security.ConvertStringSidToSid("S-1-5-18")
    admins=win32security.ConvertStringSidToSid("S-1-5-32-544")
    allowed={win32security.ConvertSidToStringSid(s) for s in (user,system,admins)}
    if not root.exists():
        root.mkdir()
        # Aún no se ha escrito ningún secreto.
        acl=win32security.ACL()
        for sid in (user,system,admins):
            acl.AddAccessAllowedAceEx(win32security.ACL_REVISION,
                win32con.CONTAINER_INHERIT_ACE|win32con.OBJECT_INHERIT_ACE,
                ntsecuritycon.FILE_ALL_ACCESS,sid)
        win32security.SetNamedSecurityInfo(str(root),win32security.SE_FILE_OBJECT,
            win32security.DACL_SECURITY_INFORMATION|win32security.PROTECTED_DACL_SECURITY_INFORMATION,
            None,None,acl,None)
    def verify(path):
        st=path.lstat()
        if st.st_file_attributes & 0x400:
            raise PermissionError("Ruta redirigida")
        sd=win32security.GetNamedSecurityInfo(str(path),win32security.SE_FILE_OBJECT,
            win32security.DACL_SECURITY_INFORMATION|win32security.OWNER_SECURITY_INFORMATION)
        if win32security.ConvertSidToStringSid(sd.GetSecurityDescriptorOwner()) not in allowed:
            raise PermissionError("Propietario no autorizado")
        dacl=sd.GetSecurityDescriptorDacl()
        if dacl is None:
            raise PermissionError("ACL ausente")
        for i in range(dacl.GetAceCount()):
            ace=dacl.GetAce(i)
            if ace[0][0]!=0 or win32security.ConvertSidToStringSid(ace[-1]) not in allowed:
                raise PermissionError("ACL no privada")
        if path==root and not sd.GetSecurityDescriptorControl()[0]&0x1000:
            raise PermissionError("Herencia no protegida")
    verify(root)
    dest=root/"identity"
    if dest.exists():
        verify(dest)
        for p in dest.iterdir():
            verify(p)
    return dest

def main():
    window=tk.Tk()
    window.title("Orienta360 · Incorporación DEMO")
    window.geometry("780x610")
    window.minsize(620,480)
    try:
        dest=private_root()
    except Exception:
        messagebox.showerror("Orienta360","No se pudo verificar el almacenamiento privado.",parent=window)
        window.destroy()
        return 1
    frame=ttk.Frame(window,padding=24)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Incorporación de terminal",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios · Identidad vinculada a este perfil de Windows").pack(anchor="w",pady=(0,12))
    status=tk.StringVar()
    identity=tk.StringVar()
    digest=tk.StringVar()
    url=tk.StringVar()
    ca_sha=tk.StringVar()
    def refresh():
        if (dest/"terminal.id").is_file() and (dest/"terminal.csr").is_file():
            identity.set((dest/"terminal.id").read_text(encoding="ascii"))
            digest.set(fingerprint((dest/"terminal.csr").read_bytes()))
            ready=(dest/"connection.json").is_file()
            status.set("Autorización importada" if ready else "Solicitud preparada")
            access.configure(state="normal" if ready else "disabled")
        else:
            status.set("Sin identidad" if not dest.exists() else "Preparación incompleta: conservar para diagnóstico")
            access.configure(state="disabled")
    def guarded(action):
        try:
            private_root()
            action()
            refresh()
        except Exception:
            messagebox.showerror("Orienta360","Operación no completada. No se han sustituido credenciales existentes.",parent=window)
    def generate():
        if not dest.exists():
            create_request(dest)
        else:
            raise FileExistsError()
    def export():
        path=filedialog.asksaveasfilename(parent=window,defaultextension=".json",filetypes=[("Solicitud Orienta360","*.json")])
        if path:
            export_request(dest,path)
    def import_auth():
        path=filedialog.askopenfilename(parent=window,filetypes=[("Autorización Orienta360","*.json")])
        if path:
            import_response(dest,path,ca_sha.get().strip(),url.get().strip())
    def professional():
        checked=private_root()
        config=load_public(checked/"connection.json",("version","url","id"))
        if config["id"]!=(checked/"terminal.id").read_text(encoding="ascii"):
            raise PermissionError("Identidad distinta")
        client=Client(server_url(config["url"]),str(checked/"ca.pem"),
            str(checked/"terminal.pem"),str(checked/"terminal.key"))
        open_desktop(window,client)
    ttk.Button(frame,text="1. Generar identidad",command=lambda:guarded(generate)).pack(anchor="w",pady=4)
    for label,value in (("Identificador del terminal",identity),("Huella SHA-256 de la solicitud",digest)):
        ttk.Label(frame,text=label).pack(anchor="w")
        ttk.Entry(frame,textvariable=value,state="readonly").pack(fill="x",pady=(0,4))
    ttk.Button(frame,text="2. Exportar solicitud pública",command=lambda:guarded(export)).pack(anchor="w",pady=4)
    ttk.Separator(frame).pack(fill="x",pady=10)
    ttk.Label(frame,text="3. Confirmar con el administrador por un canal independiente:").pack(anchor="w")
    for label,value in (("Dirección HTTPS del servidor (puerto 8443)",url),("Huella SHA-256 de la autoridad certificadora",ca_sha)):
        ttk.Label(frame,text=label).pack(anchor="w")
        ttk.Entry(frame,textvariable=value).pack(fill="x",pady=(0,4))
    ttk.Button(frame,text="4. Importar autorización",command=lambda:guarded(import_auth)).pack(anchor="w",pady=4)
    ttk.Label(frame,textvariable=status).pack(anchor="w",pady=8)
    access=ttk.Button(frame,text="Acceder al escritorio profesional",state="disabled",command=lambda:guarded(professional))
    access.pack(fill="x",pady=4)
    refresh()
    window.mainloop()
    return 0

def unattended(args):
    if args==["--self-test"]:
        with tempfile.TemporaryDirectory(dir=os.environ["LOCALAPPDATA"]) as tmp:
            root=Path(tmp)/"test-terminal"
            dest=private_root(root)
            uid,digest=create_request(dest)
            if private_root(root)!=dest or fingerprint((dest/"terminal.csr").read_bytes())!=digest or (dest/"terminal.id").read_text()!=str(uid):
                raise RuntimeError("Identity self-test failed")
            from document_renderer import render_document
            from io import BytesIO
            from zipfile import ZipFile
            from xml.etree import ElementTree
            sample=[("Identificación","FICTICIO PRUEBA · Z00Z00001A"),
                    ("Seguimiento","Ejemplo de maquetación y exportación.")]
            for fmt in ("pdf","docx","odt"):
                data=render_document("Informe DEMO",sample,fmt)
                if fmt=="pdf":
                    if not data.startswith(b"%PDF-") or len(data)<500:
                        raise RuntimeError("PDF self-test failed")
                    from pdf_memory import MemoryPDF
                    with MemoryPDF(data) as document:
                        if document.count!=1:
                            raise RuntimeError("PDF pagination self-test failed")
                        page=document.image(0,0.75)
                        try:
                            if page.width<400 or page.height<500:
                                raise RuntimeError("PDF rendering self-test failed")
                        finally:
                            page.close()
                else:
                    with ZipFile(BytesIO(data)) as archive:
                        name="word/document.xml" if fmt=="docx" else "content.xml"
                        content=archive.read(name)
                        ElementTree.fromstring(content)
                        if b"Z00Z00001A" not in content:
                            raise RuntimeError("Document self-test failed")
        return 0
    if args==["--prepare"]:
        dest=private_root()
        if not dest.exists():
            create_request(dest)
        private_root()
        if not all((dest/f).is_file() for f in ("terminal.id","terminal.csr","terminal.key")):
            return 1
        return 0
    return 2

if __name__=="__main__":
    if len(sys.argv)>1:
        # Never show modal dialogs on unattended installation or CI.
        try:
            result=unattended(sys.argv[1:])
        except Exception as exc:
            if sys.stderr is not None:
                reason=str(exc) if isinstance(exc,PermissionError) and str(exc) in (
                    "Ruta redirigida","Propietario no autorizado","ACL ausente","ACL no privada","Herencia no protegida") else "No clasificado"
                print("Terminal preparation failed:",type(exc).__name__,reason,file=sys.stderr)
            result=1
        raise SystemExit(result)
    raise SystemExit(main())

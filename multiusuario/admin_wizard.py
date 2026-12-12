"""Panel administrativo local Windows DEMO, no disponible por HTTPS.
Requiere elevación Windows; no almacenar credenciales en campos de interfaz.
"""
import ctypes
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import psycopg
from psycopg.conninfo import make_conninfo
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from windows_bootstrap import dpapi
from enrollment import fingerprint
from enrollment_exchange import approve_file,load_public
from terminal_admin import list_terminals,revoke_terminal
from user_admin_wizard import open_users
from academic_admin_wizard import open_academic
from backup_wizard import open_backups
from network_policy import load_policy
from lan_wizard import open_lan
from institution_wizard import open_centre
from branding_wizard import open_branding

def main():
    if os.name!="nt" or not ctypes.windll.shell32.IsUserAnAdmin():
        return 2
    root=Path(os.environ["ProgramData"])/"Orienta360-Server-DEMO"
    config=root/"Configuration"/"instance"
    window=tk.Tk()
    window.title("Orienta360 - Administración local DEMO")
    window.geometry("950x520")
    window.minsize(700,420)
    frame=ttk.Frame(window,padding=20)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Administración de terminales",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios. Operaciones locales con privilegios administrativos de Windows.").pack(anchor="w",pady=8)
    def connect():
        password=dpapi((root/"Configuration"/"postgres-owner.dpapi").read_bytes(),True).decode()
        dsn=make_conninfo(host="127.0.0.1",port=55432,dbname="orienta360",user="orienta_owner",
                          password=password,connect_timeout=5,options="-c statement_timeout=5000 -c lock_timeout=3000")
        return psycopg.connect(dsn,autocommit=True)
    try:
        ca_pem=(config/"ca.pem").read_bytes()
        ca=x509.load_pem_x509_certificate(ca_pem)
        ca_sha=fingerprint(ca_pem)
        local_id=(config/"terminal.json").read_text(encoding="utf-8")
        import json
        local_id=json.loads(local_id)["terminal"]
    except Exception:
        messagebox.showerror("Orienta360","No se ha encontrado una configuración válida.",parent=window)
        window.destroy()
        return 1
    ttk.Label(frame,text="Huella de la autoridad certificadora (confirmar por canal independiente)").pack(anchor="w")
    ca_display=tk.StringVar(window,value=ca_sha)
    ttk.Entry(frame,textvariable=ca_display,state="readonly").pack(fill="x",pady=(0,12))
    tree=ttk.Treeview(frame,columns=("name","uuid","state"),show="headings",selectmode="browse")
    for col,title,width in (("name","Nombre",240),("uuid","Identificador",320),("state","Estado",140)):
        tree.heading(col,text=title)
        tree.column(col,width=width)
    tree.pack(fill="both",expand=True)
    def refresh():
        with connect() as db:
            rows=list_terminals(db)
        children=tree.get_children()
        if children:
            tree.delete(*children)
        for uid,label,active in rows:
            tree.insert("","end",iid=str(uid),values=(label,str(uid),"Autorizado" if active else "Revocado"))
    def guarded(action):
        try:
            action()
            refresh()
        except Exception:
            messagebox.showerror("Orienta360","Operación no completada. Revisar configuración local; no repetir una autorización sin comprobar el registro.",parent=window)
    def approve():
        path=filedialog.askopenfilename(parent=window,filetypes=[("Solicitud pública","*.json")])
        if not path:
            return
        load_public(path,("version","id","csr"))
        uid=simpledialog.askstring("Verificación","Introduzca el UUID recibido por un canal de confianza independiente:",parent=window)
        if not uid:
            return
        sha=simpledialog.askstring("Verificación","Introduzca la huella SHA-256 recibida por ese mismo canal:",parent=window)
        if not sha:
            return
        label=simpledialog.askstring("Terminal","Nombre del puesto (sin datos personales):",parent=window)
        if not label:
            return
        policy=load_policy(root/"Runtime"/"network.json")
        if (root/"Configuration"/"lan-stage").exists():
            raise RuntimeError("Activación pendiente: revisar el estado")
        url=policy.url
        if not messagebox.askyesno("Confirmar","Autorizar esta identidad DEMO para "+url+"?",parent=window):
            return
        output=filedialog.asksaveasfilename(parent=window,defaultextension=".json",filetypes=[("Autorización pública","*.json")])
        if not output:
            return
        key=serialization.load_pem_private_key((config/"ca.key").read_bytes(),password=None)
        with connect() as db:
            approve_file(db,key,ca,path,output,uid.strip(),sha.strip(),label.strip(),url)
        messagebox.showinfo("Orienta360","Autorización pública generada. Verifique la huella de CA por canal independiente.",parent=window)
    def revoke():
        selected=tree.selection()
        if not selected:
            return
        uid=selected[0]
        if uid==local_id:
            messagebox.showwarning("Orienta360","El terminal inicial del servidor está protegido en este asistente.",parent=window)
            return
        if messagebox.askyesno("Revocar","Revocar definitivamente la identidad seleccionada?",parent=window):
            with connect() as db:
                revoke_terminal(db,uid)
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=12)
    for label,action in (("Actualizar",refresh),("Autorizar solicitud",approve),("Revocar seleccionado",revoke)):
        ttk.Button(bar,text=label,command=lambda a=action:guarded(a)).pack(side="left",padx=(0,8))
    ttk.Button(bar,text="Profesionales y permisos",command=lambda:guarded(lambda:open_users(window,connect))).pack(side="right")
    ttk.Button(bar,text="Cursos y alumnado",command=lambda:guarded(lambda:open_academic(window,connect))).pack(side="right",padx=4)
    ttk.Button(frame,text="Copias de seguridad",command=lambda:guarded(lambda:open_backups(window,root))).pack(fill="x",pady=4)
    ttk.Button(frame,text="Configuración de red local",command=lambda:guarded(lambda:open_lan(window,root))).pack(fill="x",pady=4)
    ttk.Button(frame,text="Configuración institucional",command=lambda:guarded(lambda:open_centre(window,connect))).pack(fill="x",pady=4)
    ttk.Button(frame,text="Identidad gráfica del centro",command=lambda:guarded(lambda:open_branding(window,connect))).pack(fill="x",pady=4)
    guarded(refresh)
    window.mainloop()
    return 0

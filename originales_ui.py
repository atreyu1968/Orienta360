"""Biblioteca de PDFs originales públicos. No se modifican ni rellenan los originales."""
import tkinter as tk
from tkinter import ttk,messagebox
import webbrowser
from originales import ORIGINALS,source,versions,download_one,root_path

def mount_originals(tabs,allow_network=True):
    frame=ttk.Frame(tabs,padding=12)
    tabs.add(frame,text="Originales oficiales")
    ttk.Label(frame,text="Curso 2026-2027 · Originales públicos sin datos personales. Descarga voluntaria.",wraplength=700).pack(anchor="w",pady=6)
    table=ttk.Treeview(frame,columns=("codigo","documento","paginas","local"),show="headings",selectmode="browse",height=7)
    for c,w in zip(("codigo","documento","paginas","local"),(105,320,65,125)):
        table.heading(c,text=c.capitalize())
        table.column(c,width=w)
    table.pack(fill="both",expand=True)
    label=tk.StringVar()
    ttk.Label(frame,textvariable=label,wraplength=760).pack(anchor="w",pady=10)
    current={}
    def refresh():
        previous=table.selection()
        table.delete(*table.get_children())
        current.clear()
        for code,(title,filename,pages,notes) in ORIGINALS.items():
            current[code]=versions(root_path(),code)
            table.insert("","end",iid=code,values=(code,title,pages,f"{len(current[code])} copia(s) válida(s)"))
        if previous and table.exists(previous[0]):
            table.selection_set(previous[0])
        detail()
    def selected():
        sel=table.selection()
        return sel[0] if sel else None
    def detail(_=None):
        code=selected()
        if code:
            label.set(ORIGINALS[code][3]+" | "+("SHA-256 verificada localmente; no certifica vigencia ni firma." if current.get(code) else "Sin copia local verificada."))
        else:
            label.set("Seleccione un anexo.")
    def download():
        if not allow_network:return
        code=selected()
        if not code or not messagebox.askyesno("Descargar original","Se conectará al portal público de Canarias, sin transmitir información del alumnado. ¿Continuar?",parent=frame):
            return
        try:
            frame.configure(cursor="watch")
            frame.update_idletasks()
            download_one(root_path(),code,True)
            refresh()
        except Exception as exc:
            messagebox.showerror("Descarga",str(exc),parent=frame)
        finally:
            frame.configure(cursor="")
    def open_local():
        if not allow_network:return
        code=selected()
        if not code:
            return
        copies=versions(root_path(),code)
        if not copies:
            messagebox.showinfo("Original","No existe copia local verificada.",parent=frame)
            return
        # Solo PDF público; se abre con visor del sistema, no se ejecuta código de plantilla.
        if messagebox.askyesno("Abrir PDF","Abrir el original público verificado en el visor del sistema. ¿Continuar?",parent=frame):
            webbrowser.open(copies[0][1].resolve().as_uri())
    def open_public():
        if not allow_network:return
        code=selected()
        if code and messagebox.askyesno("Fuente oficial","¿Abrir el enlace público en el navegador?",parent=frame):
            webbrowser.open(source(code))
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    for title,cmd in [("Descargar / actualizar",download),("Abrir copia local",open_local),("Fuente oficial",open_public),("Comprobar integridad",refresh)]:
        ttk.Button(bar,text=title,command=cmd,state="normal" if allow_network or cmd==refresh else "disabled").pack(side="left",padx=4)
    if not allow_network:
        ttk.Label(frame,text="Para descargar o abrir documentos públicos, cierre la sesión y utilice Recursos públicos del lanzador.",wraplength=730).pack(anchor="w",pady=6)
    table.bind("<<TreeviewSelect>>",detail)
    refresh()

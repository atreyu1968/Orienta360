"""Biblioteca pública accesible solo desde el lanzador, sin almacén abierto."""
import tkinter as tk
from tkinter import ttk,messagebox
import webbrowser
from catalogo import CATALOG
from originales_ui import mount_originals
from curriculo_fp_ui import mount as mount_curriculum

def open_public_library(parent):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Recursos públicos")
    win.geometry(f"{min(980,win.winfo_screenwidth()-60)}x{min(620,win.winfo_screenheight()-100)}")
    win.transient(parent)
    win.grab_set()
    ttk.Label(win,text="Consulta pública independiente. No abra expedientes ni adjunte documentos personales a servicios externos.",wraplength=900).pack(anchor="w",padx=10,pady=8)
    tabs=ttk.Notebook(win)
    tabs.pack(fill="both",expand=True,padx=10,pady=5)
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Catálogo documental")
    query=tk.StringVar()
    ttk.Entry(frame,textvariable=query).pack(fill="x",pady=4)
    table=ttk.Treeview(frame,columns=("name","category"),show="headings",selectmode="browse")
    table.heading("name",text="Referencia pública")
    table.heading("category",text="Ámbito")
    table.column("name",width=600)
    table.column("category",width=200)
    table.pack(fill="both",expand=True)
    def refresh(*_):
        table.delete(*table.get_children())
        q=query.get().strip().casefold()
        for i,r in enumerate(CATALOG):
            if r["source"] and q in (r["id"]+" "+r["name"]+" "+r["category"]).casefold():
                table.insert("","end",iid=str(i),values=(r["id"]+" · "+r["name"],r["category"]))
    def visit():
        sel=table.selection()
        if not sel:return
        url=CATALOG[int(sel[0])]["source"]
        if messagebox.askyesno("Fuente pública","¿Abrir esta referencia pública en el navegador?",parent=win):
            webbrowser.open(url)
    ttk.Button(frame,text="Consultar fuente pública",command=visit).pack(anchor="w",pady=4)
    query.trace_add("write",refresh)
    refresh()
    mount_originals(tabs,allow_network=True)
    mount_curriculum(tabs,allow_network=True)
    ttk.Button(win,text="Cerrar",command=win.destroy).pack(anchor="e",padx=10,pady=5)
    win.bind("<Escape>",lambda e:win.destroy())

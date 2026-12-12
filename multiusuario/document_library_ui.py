"""Biblioteca documental de consulta. No transmite expedientes ni descarga automáticamente."""
import tkinter as tk
from tkinter import ttk,messagebox
import webbrowser
from urllib.parse import urlsplit
from document_catalog import CATALOG
from aux_documents import definitions
from document_models import TEMPLATES,ORIGINALS,public_reference

def open_library(parent):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Biblioteca documental")
    win.geometry("990x620")
    win.minsize(720,460)
    win.transient(parent)
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Biblioteca documental",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Referencias públicas y modelos auxiliares. Vigencia y aplicación pendientes de revisión.",wraplength=900).pack(anchor="w",pady=6)
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=6)
    query=tk.StringVar(win)
    category=tk.StringVar(win,value="Todas")
    ttk.Label(bar,text="Buscar").pack(side="left")
    ttk.Entry(bar,textvariable=query).pack(side="left",fill="x",expand=True,padx=6)
    ttk.Combobox(bar,textvariable=category,values=["Todas"]+sorted({r["category"] for r in CATALOG}),state="readonly",width=25).pack(side="left")
    tree=ttk.Treeview(frame,columns=("code","title","kind"),show="headings",selectmode="browse")
    for col,label,width in (("code","Código",100),("title","Documento",390),("kind","Procedencia",230)):
        tree.heading(col,text=label)
        tree.column(col,width=width)
    tree.pack(fill="both",expand=True)
    detail=tk.StringVar(win)
    ttk.Label(frame,textvariable=detail,wraplength=900).pack(fill="x",pady=8)
    all_records=CATALOG+definitions()
    records={}
    def refresh(*_):
        children=tree.get_children()
        if children:
            tree.delete(*children)
        records.clear()
        term=query.get().strip().casefold()
        for row in all_records:
            if category.get()!="Todas" and row["category"]!=category.get():
                continue
            if term not in " ".join((row["id"],row["name"],row["kind"],row["category"])).casefold():
                continue
            records[row["id"]]=row
            tree.insert("","end",iid=row["id"],values=(row["id"],row["name"],row["kind"]))
        detail.set(f"{len(records)} referencias. Seleccione un documento.")
        original.configure(state="disabled")
        source.configure(state="disabled")
    def selected():
        ids=tree.selection()
        return records.get(ids[0]) if ids else None
    def describe(*_):
        row=selected()
        if not row:
            return
        code=row["id"]
        lines=[row["name"],row["review"]]
        if "fields" in row:
            lines.append("Referencia: "+row["anexo"]+" · Cotejo registrado: "+row["cotejo"])
            lines.append("Apartados: "+", ".join(row["fields"]))
            lines.append("Consulta únicamente; no genera un documento oficial.")
        if code in TEMPLATES:
            lines.append("Modelo interno disponible como definición: "+", ".join(TEMPLATES[code][1]))
            lines.append("Editor multiusuario específico pendiente.")
        if code in ORIGINALS:
            lines.append("Original de referencia: "+ORIGINALS[code][3])
        detail.set("\n".join(lines))
        original.configure(state="normal" if public_reference(code) else "disabled")
        source.configure(state="normal" if row["source"] else "disabled")
    def visit(direct):
        row=selected()
        if not row:
            return
        url=public_reference(row["id"]) if direct else row["source"]
        if not url:
            return
        parsed=urlsplit(url)
        if parsed.scheme!="https" or parsed.hostname!="www.gobiernodecanarias.org" or parsed.username or parsed.password:
            return
        if messagebox.askyesno("Fuente pública","Abrir la referencia pública en el navegador? No se enviará información del expediente.",parent=win):
            webbrowser.open(url)
    actions=ttk.Frame(frame)
    actions.pack(fill="x")
    source=ttk.Button(actions,text="Consultar fuente pública",command=lambda:visit(False))
    source.pack(side="left",padx=4)
    original=ttk.Button(actions,text="Consultar PDF original",command=lambda:visit(True))
    original.pack(side="left",padx=4)
    ttk.Button(actions,text="Cerrar",command=win.destroy).pack(side="right")
    query.trace_add("write",refresh)
    category.trace_add("write",refresh)
    tree.bind("<<TreeviewSelect>>",describe)
    refresh()

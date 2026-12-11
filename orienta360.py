"""Orienta360 0.36: demostración con datos exclusivamente ficticios."""
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
import time
from academic_ui import mount
from originales_ui import mount_originals
from configuracion_ui import mount_centre
from agenda_ui import mount as mount_agenda
from curriculo_fp_ui import mount as mount_curriculum
from neae_ui import mount as mount_neae
from protocolos_ui import mount as mount_protocolos
from asistencia_ui import mount as mount_asistencia
from vocacion_ui import mount as mount_vocacion
from tutoria_ui import mount as mount_tutoria
from institucional_ui import mount as mount_institutional
from permisos import restricted,audit_rows
from contextlib import nullcontext
from navegacion import attach
from expediente_ui import open_expediente

from catalogo import CATALOG as RECORDS

CATALOG = [(r["category"], r["id"]+" · "+r["name"], r["kind"], r["source"]) for r in RECORDS]

def filtered(query, category):
    query = query.casefold().strip()
    return [i for i, item in enumerate(CATALOG)
            if (category == "Todas" or item[0] == category)
            and query in " ".join(item[:3]).casefold()]

def main(db=None, idle_seconds=300, session=None):
    with restricted(db,session) if db is not None else nullcontext():
        desktop(db,idle_seconds,session)

def desktop(db,idle_seconds,session):
    root = tk.Tk()
    root.title("Orienta360 | Escritorio de demostración")
    width=min(1180,max(640,root.winfo_screenwidth()-60))
    height=min(680,max(460,root.winfo_screenheight()-100))
    root.geometry(f"{width}x{height}")
    root.minsize(min(900,width),min(520,height))
    if db is not None:
        root.title("Orienta360 | Demostración cifrada")
        last=[time.monotonic()]
        def activity(_event):
            last[0]=time.monotonic()
        for pattern in ("<KeyPress>","<ButtonPress>","<Motion>","<MouseWheel>"):
            root.bind_all(pattern,activity,add="+")
        def idle_check():
            if time.monotonic()-last[0]>=idle_seconds:
                root.destroy()
            else:
                root.after(1000,idle_check)
        root.after(1000,idle_check)
    style = ttk.Style(root)
    style.configure("Treeview", rowheight=26)
    style.configure("NavHeading.TLabel",font=("Segoe UI",10,"bold"),foreground="#24496c")
    style.layout("Workspace.TNotebook.Tab",[])
    header = tk.Frame(root, bg="#24496c", padx=16, pady=8)
    header.pack(fill="x")
    tk.Label(header, text="Orienta360", font=("Segoe UI", 19, "bold"),
             fg="white", bg="#24496c").pack(anchor="w")
    tk.Label(header, text=("Canarias · Escritorio 0.36 · DEMO CIFRADA" if db is not None else "Canarias · Escritorio 0.36 · DEMO TEMPORAL"),
             font=("Segoe UI", 11), fg="white", bg="#24496c").pack(anchor="w")
    if session is not None:
        tk.Label(header,text=f"Usuario: {session.login} | {session.role}",fg="white",bg="#24496c").pack(anchor="w")
    shell=ttk.Frame(root)
    shell.pack(fill="both",expand=True)
    sidebar=ttk.Frame(shell,width=238)
    sidebar.pack(side="left",fill="y")
    ttk.Separator(shell,orient="vertical").pack(side="left",fill="y")
    tabs=ttk.Notebook(shell,style="Workspace.TNotebook")
    tabs.pack(side="left",fill="both",expand=True)
    academic = ttk.Frame(tabs)
    area = ttk.Frame(tabs, padding=18)
    technical=session is not None and session.role=="administrador"
    if not technical:
        tabs.add(academic, text="Cursos y alumnado (demo)")
    tabs.add(area, text="Biblioteca documental")
    mount_originals(tabs,allow_network=db is None)
    if technical:
        mount_centre(tabs,db)
        audit=ttk.Frame(tabs,padding=10)
        tabs.add(audit,text="Auditoría técnica")
        cols=("fecha","usuario","evento","recurso","registro","formato")
        tree_audit=ttk.Treeview(audit,columns=cols,show="headings")
        for col,w in zip(cols,(185,65,155,170,75,60)):
            tree_audit.heading(col,text=col.capitalize())
            tree_audit.column(col,width=w)
        tree_audit.pack(fill="both",expand=True)
        def reload_audit():
            tree_audit.delete(*tree_audit.get_children())
            for row in audit_rows(db):
                tree_audit.insert("","end",values=tuple("" if x is None else x for x in row))
        ttk.Button(audit,text="Actualizar últimos 500 eventos",command=reload_audit).pack(anchor="w")
        reload_audit()
    else:
        academic_db=mount(academic,db)
        if session is None:
            mount_centre(tabs,academic_db)
        mount_agenda(tabs,academic_db)
        mount_neae(tabs,academic_db)
        mount_protocolos(tabs,academic_db,allow_network=db is None)
        mount_asistencia(tabs,academic_db)
        mount_vocacion(tabs,academic_db)
        mount_tutoria(tabs,academic_db)
        mount_institutional(tabs,academic_db)
        mount_curriculum(tabs,allow_network=db is None)
    ttk.Label(area, text="Demostración sin datos personales. Originales pendientes de revisión.",
              wraplength=670).pack(anchor="w", pady=(0, 12))
    filters = ttk.Frame(area)
    filters.pack(fill="x", pady=(0, 10))
    query = tk.StringVar()
    category = tk.StringVar(value="Todas")
    ttk.Label(filters, text="Buscar:").pack(side="left")
    ttk.Entry(filters, textvariable=query).pack(side="left", fill="x", expand=True, padx=8)
    ttk.Combobox(filters, textvariable=category, state="readonly",
                 values=["Todas"] + sorted({item[0] for item in CATALOG}),
                 width=25).pack(side="left")
    tablebox = ttk.Frame(area)
    tablebox.pack(fill="both", expand=True)
    tree = ttk.Treeview(tablebox, columns=("category", "name", "kind"), show="headings", selectmode="browse")
    for col, label, width in [("category", "Ámbito", 205), ("name", "Documento", 390), ("kind", "Tipo", 145)]:
        tree.heading(col, text=label)
        tree.column(col, width=width, minwidth=80)
    scroll = ttk.Scrollbar(tablebox, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)
    info = tk.StringVar()
    ttk.Label(area, textvariable=info, wraplength=670).pack(anchor="w", pady=10)
    bottom = ttk.Frame(area)
    bottom.pack(fill="x")
    def refresh(*_):
        tree.delete(*tree.get_children())
        rows = filtered(query.get(), category.get())
        for i in rows:
            tree.insert("", "end", iid=str(i), values=CATALOG[i][:3])
        info.set(str(len(rows)) + " documentos de referencia. Selecciona uno para consultar su fuente.")
    def details(_=None):
        sel = tree.selection()
        if sel:
            cat, name, kind, url = CATALOG[int(sel[0])]
            info.set(name + " · " + kind + ". " + ("Fuente pública; no equivale a original verificado." if url else "Modelo interno pendiente de diseño y validación."))
    def open_source():
        if db is not None:return
        sel = tree.selection()
        if not sel:
            return
        url = CATALOG[int(sel[0])][3]
        if not url:
            messagebox.showinfo("Modelo interno", "No hay plantilla oficial enlazada.")
        elif messagebox.askyesno("Consulta externa", "Se abrirá la fuente pública en el navegador. ¿Continuar?"):
            webbrowser.open(url)
    ttk.Button(bottom, text="Consultar fuente pública", command=open_source,state="normal" if db is None else "disabled").pack(side="left")
    ttk.Button(bottom, text="Cerrar sesión" if db is not None else "Salir", command=root.destroy).pack(side="right")
    if db is not None:
        ttk.Button(header,text="Bloquear y cerrar sesión",command=root.destroy).pack(anchor="e")
    if db is not None:
        ttk.Label(area,text="Consultas externas: cierre la sesión y abra Recursos públicos desde el lanzador.",wraplength=670).pack(anchor="w")
    query.trace_add("write", refresh)
    category.trace_add("write", refresh)
    tree.bind("<<TreeviewSelect>>", details)
    refresh()
    if not technical:
        ttk.Button(sidebar,text="Buscar expediente",command=lambda:open_expediente(root,academic_db)).pack(fill="x",padx=8,pady=(8,0))
    attach(sidebar,tabs)
    ttk.Button(sidebar,text="Cerrar sesión" if db is not None else "Salir",command=root.destroy).pack(fill="x",padx=8,pady=8)
    root.mainloop()

if __name__ == "__main__":
    main()

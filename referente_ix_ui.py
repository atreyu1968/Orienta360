"""Editor modal de materias/ámbitos IX. La competencia se selecciona en la ficha."""
import tkinter as tk
from tkinter import ttk,messagebox
from referente_ix_guardado import subject_tables,VARIANTS
from referente_ix_matriz import prepare

TITLES={"IX.C-PRI":"Primaria","IX.C-ESO":"ESO","IX.D-MAT":"Ámbitos y materias PDC"}
def open_matrix(parent,code,subjects,accept,editable=True):
    tables=subject_tables(code)
    rows=prepare(VARIANTS[code],subjects)
    initial={(r["tabla"],r["columna"]):r["nivel"] for r in rows}
    win=tk.Toplevel(parent)
    win.title("Matriz IX · Materias y ámbitos · DEMO")
    win.geometry(f"{min(860,win.winfo_screenwidth()-60)}x{min(700,win.winfo_screenheight()-100)}")
    win.transient(parent)
    win.grab_set()
    def close():
        win.destroy()
        if parent.winfo_exists():parent.grab_set()
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Seleccione únicamente niveles valorados por el equipo docente. Sin valorar no produce marca. Las competencias se consignan en la ficha principal.",wraplength=790).pack(anchor="w",pady=6)
    tabs=ttk.Notebook(frame)
    tabs.pack(fill="both",expand=True)
    variables={}
    progress=tk.StringVar()
    def count(*_):
        progress.set(f"{sum(v.get()!='Sin valorar' for v in variables.values())} de {len(variables)} columnas con valoración")
    for key,table in tables.items():
        tab=ttk.Frame(tabs,padding=8)
        tabs.add(tab,text=TITLES[key])
        outer=ttk.Frame(tab);outer.pack(fill="both",expand=True)
        surface=tk.Canvas(outer,highlightthickness=0)
        scroll=ttk.Scrollbar(outer,orient="vertical",command=surface.yview)
        scroll.pack(side="right",fill="y")
        surface.configure(yscrollcommand=scroll.set)
        surface.pack(side="left",fill="both",expand=True)
        body=ttk.Frame(surface,padding=6)
        item=surface.create_window((0,0),window=body,anchor="nw")
        body.bind("<Configure>",lambda e,c=surface:c.configure(scrollregion=c.bbox("all")))
        surface.bind("<Configure>",lambda e,c=surface,i=item:c.itemconfigure(i,width=e.width))
        body.columnconfigure(0,weight=1)
        for i,label in enumerate(table["labels"]):
            ttk.Label(body,text=label,wraplength=460).grid(row=i,column=0,sticky="w",pady=5)
            v=tk.StringVar(value=initial.get((key,i),"Sin valorar"))
            variables[key,i]=v
            ttk.Combobox(body,textvariable=v,values=("Sin valorar",)+table["levels"],state="readonly" if editable else "disabled",width=18).grid(row=i,column=1,sticky="e",padx=5,pady=4)
            v.trace_add("write",count)
    ttk.Label(frame,textvariable=progress).pack(anchor="w",pady=5)
    count()
    def save():
        try:
            values=[{"tabla":key,"columna":i,"nivel":v.get()} for (key,i),v in variables.items()]
            checked=prepare(VARIANTS[code],values)
            if any(r["revision_posicion"] for r in checked):
                if not messagebox.askyesno("Revisión gráfica pendiente","Hay celdas con texto impreso que requieren cotejo antes de un futuro PDF. ¿Conservar la valoración manual?",parent=win):return
            accept([{k:r[k] for k in ("tabla","columna","nivel")} for r in checked])
            close()
        except ValueError as exc:messagebox.showerror("Matriz IX",str(exc),parent=win)
    bar=ttk.Frame(frame);bar.pack(fill="x")
    if editable:ttk.Button(bar,text="Aplicar selecciones",command=save).pack(side="left")
    ttk.Button(bar,text="Cerrar / cancelar",command=close).pack(side="right")

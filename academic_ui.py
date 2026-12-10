"""Interfaz académica de demostración. Nunca importar alumnado real."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from permisos import record
from expediente_ui import open_expediente
from academic_admin_ui import new_year, choose_active, new_teaching, group_editor, transfer_dialog
from academic_demo import open_demo, group_list, roster, history, parse_csv, preview, apply_import, DEMO_CSV, MAX_BYTES

def mount(parent,db=None):
    persistent=db is not None
    if db is None:
        db=open_demo()
        parent.bind("<Destroy>",lambda e: db.close() if e.widget is parent else None,add="+")
    area=ttk.Frame(parent,padding=14)
    area.pack(fill="both",expand=True)
    ttk.Label(area,text=("DEMO CIFRADA: exclusivamente datos ficticios. Los cambios se conservan." if persistent else "DEMO: exclusivamente datos ficticios. Los cambios se eliminan al cerrar."),
              wraplength=680).pack(anchor="w",pady=(0,8))
    groups={ f"{row[0]} | "+" | ".join(map(str,row[1:])):row[0] for row in group_list(db)}
    selection=tk.StringVar(value=next(iter(groups)))
    controls=ttk.Frame(area)
    controls.pack(fill="x")
    ttk.Label(controls,text="Curso y grupo:").pack(side="left")
    group_combo=ttk.Combobox(controls,textvariable=selection,values=list(groups),state="readonly")
    group_combo.pack(side="left",fill="x",expand=True,padx=6)
    date_var=tk.StringVar()
    ttk.Label(controls,text="Fecha de alta:").pack(side="left")
    ttk.Entry(controls,textvariable=date_var,width=12).pack(side="left")
    cols=("cial","nombre","apellidos","alta","baja")
    table=ttk.Treeview(area,columns=cols,show="headings",selectmode="browse",height=10)
    for col,w in zip(cols,(120,170,130,100,100)):
        table.heading(col,text=col.capitalize())
        table.column(col,width=w)
    table.pack(fill="both",expand=True,pady=8)
    status=tk.StringVar()
    ttk.Label(area,textvariable=status).pack(anchor="w")
    def refresh(*_):
        gid=groups[selection.get()]
        record(db,"LECTURA_GRUPO","grupos",gid)
        year=db.execute("SELECT c.inicio FROM cursos_academicos c JOIN grupos g ON g.curso_id=c.id WHERE g.id=?",(gid,)).fetchone()[0]
        if _ or not date_var.get():
            date_var.set(f"{year}-09-10")
        table.delete(*table.get_children())
        for i,row in enumerate(roster(db,groups[selection.get()])):
            table.insert("","end",iid=str(i),values=row[1:5]+(row[5] or "",),tags=(str(row[0]),))
        status.set(f"{len(table.get_children())} matrículas (incluye bajas).")
    def show_history():
        sel=table.selection()
        if not sel:
            return
        aid=int(table.item(sel[0],"tags")[0])
        record(db,"LECTURA_HISTORIAL","alumnado",aid)
        win=tk.Toplevel(parent)
        win.title("Historial académico de demostración")
        win.geometry("760x300")
        cols=("curso","enseñanza","nivel","grupo","alta","baja")
        t=ttk.Treeview(win,columns=cols,show="headings")
        for c,w in zip(cols,(100,180,60,65,100,100)):
            t.heading(c,text=c.capitalize())
            t.column(c,width=w)
        for row in history(db,aid):
            t.insert("","end",values=(*row[:5],row[5] or ""))
        t.pack(fill="both",expand=True,padx=12,pady=12)
    def import_csv(raw):
        try:
            rows=parse_csv(raw)
            gid=groups[selection.get()]
            year=db.execute("SELECT c.inicio FROM cursos_academicos c JOIN grupos g ON g.curso_id=c.id WHERE g.id=?",(gid,)).fetchone()[0]
            start=date_var.get().strip()
            decisions=preview(db,rows,gid,start)
        except Exception as exc:
            messagebox.showerror("Importación",str(exc),parent=parent)
            return
        win=tk.Toplevel(parent)
        win.title("Previsualización CSV")
        win.geometry("950x430")
        ttk.Label(win,text=f"Grupo: {selection.get()} | Fecha de alta de prueba: {start}",wraplength=850).pack(padx=10,pady=8)
        cols=("fila","cial","nombre","acción","motivo")
        t=ttk.Treeview(win,columns=cols,show="headings")
        for c,w in zip(cols,(45,105,130,105,400)):
            t.heading(c,text=c.capitalize())
            t.column(c,width=w)
        for d in decisions:
            t.insert("","end",values=(d.line,d.cial,d.nombre,d.action,d.reason))
        t.pack(fill="both",expand=True,padx=10)
        buttons=ttk.Frame(win,padding=10)
        buttons.pack(fill="x")
        def confirm():
            if not messagebox.askyesno("Confirmar","¿Aplicar el lote completo a la base de demostración?",parent=win):
                return
            try:
                n=apply_import(db,rows,gid,start,decisions)
                win.destroy()
                refresh()
                messagebox.showinfo("Importación",f"{n} matrículas añadidas.",parent=parent)
            except Exception as exc:
                messagebox.showerror("Importación",str(exc),parent=win)
        ttk.Button(buttons,text="Confirmar lote",command=confirm,state="disabled" if any(d.action=="ERROR" for d in decisions) else "normal").pack(side="left")
        ttk.Button(buttons,text="Cancelar",command=win.destroy).pack(side="right")
        win.transient(parent.winfo_toplevel())
        win.grab_set()
    def choose():
        if not messagebox.askyesno("Solo demostración","Seleccione exclusivamente un CSV de datos ficticios. ¿Continuar?",parent=parent):
            return
        p=filedialog.askopenfilename(parent=parent,filetypes=[("CSV","*.csv")])
        if p:
            try:
                with Path(p).open("rb") as f:
                    raw=f.read(MAX_BYTES+1)
                import_csv(raw)
            except OSError as exc:
                messagebox.showerror("CSV",str(exc),parent=parent)
    actions=ttk.Frame(area)
    actions.pack(fill="x",pady=8)
    def expediente_selected():
        sel=table.selection()
        aid=int(table.item(sel[0],"tags")[0]) if sel else None
        open_expediente(parent,db,aid)
    ttk.Button(actions,text="Expediente individual",command=expediente_selected).pack(side="left")
    ttk.Button(actions,text="Historial",command=show_history).pack(side="left",padx=5)
    table.bind("<Double-1>",lambda e:expediente_selected())
    ttk.Button(actions,text="Importar CSV ficticio",command=choose).pack(side="left",padx=5)
    ttk.Button(actions,text="Probar CSV de ejemplo",command=lambda:import_csv(DEMO_CSV.encode())).pack(side="left")
    def reload_groups():
        old=groups.get(selection.get())
        groups.clear()
        groups.update({f"{row[0]} | "+" | ".join(map(str,row[1:])):row[0] for row in group_list(db)})
        group_combo.configure(values=list(groups))
        selection.set(next((k for k,v in groups.items() if v==old),next(iter(groups))))
    def move_selected():
        sel=table.selection()
        if not sel:
            messagebox.showinfo("Traslado","Seleccione un alumno.",parent=parent)
            return
        transfer_dialog(parent,db,int(table.item(sel[0],"tags")[0]),groups[selection.get()],refresh)
    admin=ttk.Frame(area)
    admin.pack(fill="x")
    for label,command in [("Nuevo curso",lambda:new_year(parent,db,reload_groups)),("Activar curso",lambda:choose_active(parent,db,reload_groups)),("Enseñanza",lambda:new_teaching(parent,db,reload_groups)),("Nuevo grupo",lambda:group_editor(parent,db,reload_groups)),("Editar grupo",lambda:group_editor(parent,db,reload_groups,groups[selection.get()])),("Trasladar",move_selected)]:
        ttk.Button(admin,text=label,command=command).pack(side="left",padx=2)
    selection.trace_add("write",refresh)
    refresh()
    return db

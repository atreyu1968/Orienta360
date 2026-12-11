"""Concesión masiva explícita de permisos DEMO desde administración local."""
import tkinter as tk
from tkinter import ttk,messagebox
from academic_admin import list_courses
from enrollment_academic import list_groups
from user_admin import preview_group_access,grant_group_access

def open_group_permissions(parent,connect,uid,login,on_complete):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Permisos por grupo DEMO")
    win.geometry("820x590")
    win.minsize(620,450)
    win.transient(parent)
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Conceder permisos a un grupo",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Profesional: "+login+" · Solo datos ficticios").pack(anchor="w",pady=6)
    with connect() as db:
        active=[r for r in list_courses(db) if r[3]=="activo"]
        if not active:
            messagebox.showwarning("Orienta360","No existe un curso activo.",parent=win)
            win.destroy()
            return
        course_id,start,end,_=active[0]
        groups=list_groups(db,course_id)
    ttk.Label(frame,text=f"Curso activo: {start}/{end}").pack(anchor="w")
    group=ttk.Combobox(frame,state="readonly",values=[f"{r[3]} · {r[1]} · {r[2]} ({r[4]})" for r in groups])
    group.pack(fill="x",pady=6)
    mode=tk.StringVar(win,value="lectura")
    modes=ttk.Frame(frame)
    modes.pack(fill="x")
    ttk.Radiobutton(modes,text="Lectura",value="lectura",variable=mode).pack(side="left",padx=4)
    ttk.Radiobutton(modes,text="Edición",value="edicion",variable=mode).pack(side="left",padx=4)
    ttk.Label(frame,text="La concesión no se extiende automáticamente a futuras matrículas.").pack(anchor="w",pady=6)
    table=ttk.Treeview(frame,columns=("cial","actual","result"),show="headings",height=10)
    for key,label,width in (("cial","CIAL ficticio",160),("actual","Permiso actual",160),("result","Permiso resultante",160)):
        table.heading(key,text=label)
        table.column(key,width=width)
    table.pack(fill="both",expand=True)
    status=tk.StringVar(win,value="Seleccione grupo y previsualice.")
    ttk.Label(frame,textvariable=status,wraplength=740).pack(anchor="w",pady=6)
    prepared=None
    def invalidate(*_):
        nonlocal prepared
        prepared=None
        confirm.configure(state="disabled")
        children=table.get_children()
        if children:
            table.delete(*children)
        status.set("Seleccione grupo y previsualice.")
    def preview():
        nonlocal prepared
        invalidate()
        if group.current()<0:
            raise ValueError("Seleccione grupo")
        gid=groups[group.current()][0]
        selected_mode=mode.get()
        with connect() as db,db.transaction():
            # Mantener una única instantánea de lectura para el recuento y la tabla.
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            snapshot=preview_group_access(db,uid,course_id,gid,selected_mode)
            rows=db.execute("""SELECT p.cial,a.editar FROM orienta.matriculas m
                JOIN orienta.alumnado p ON p.id=m.alumno_id
                LEFT JOIN orienta.acceso_expediente a ON a.alumno_id=p.id AND a.usuario_id=%s
                WHERE m.curso_id=%s AND m.grupo_id=%s ORDER BY p.id""",(uid,course_id,gid)).fetchall()
        for cial,edit in rows:
            current="Sin acceso" if edit is None else ("Edición" if edit else "Lectura")
            target="Edición" if edit or selected_mode=="edicion" else "Lectura"
            table.insert("","end",values=(cial,current,target))
        status.set(f"Nuevos: {snapshot['nuevos']} · Ampliados: {snapshot['ampliados']} · Conservados: {snapshot['conservados']}")
        if snapshot["ids"]:
            prepared=(gid,selected_mode,snapshot["ids"])
            confirm.configure(state="normal")
    def apply():
        if prepared is None:
            return
        gid,selected_mode,ids=prepared
        if not messagebox.askyesno("Confirmar",f"Conceder {selected_mode} a los {len(ids)} expedientes revisados? Los permisos superiores se conservarán.",parent=win):
            return
        with connect() as db:
            changed=grant_group_access(db,uid,course_id,gid,selected_mode,ids)
        invalidate()
        messagebox.showinfo("Orienta360",f"Permisos modificados: {changed}.",parent=win)
        on_complete()
        win.destroy()
    def guarded(action):
        try:
            action()
        except Exception:
            invalidate()
            messagebox.showerror("Orienta360","Operación no completada. Revise el grupo y vuelva a previsualizar.",parent=win)
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=6)
    ttk.Button(bar,text="Previsualizar",command=lambda:guarded(preview)).pack(side="left",padx=4)
    confirm=ttk.Button(bar,text="Confirmar concesión",state="disabled",command=lambda:guarded(apply))
    confirm.pack(side="left",padx=4)
    ttk.Button(bar,text="Cerrar",command=win.destroy).pack(side="right")
    group.bind("<<ComboboxSelected>>",invalidate)
    mode.trace_add("write",invalidate)
    if groups:
        group.current(0)

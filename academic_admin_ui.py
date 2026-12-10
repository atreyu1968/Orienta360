"""Diálogos de administración académica, solo para la demostración."""
import tkinter as tk
from tkinter import ttk, messagebox
from academic_admin import years, teachings, create_year, activate_year, create_teaching, save_group, transfer
from academic_demo import group_list

def dialog(parent,title,fields,action,refresh):
    win=tk.Toplevel(parent)
    win.title(title)
    win.transient(parent.winfo_toplevel())
    win.grab_set()
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    variables={}
    for i,(label,default,options) in enumerate(fields):
        ttk.Label(frame,text=label).grid(row=i,column=0,sticky="w",pady=4)
        var=tk.StringVar(value=default)
        variables[label]=var
        widget=ttk.Combobox(frame,textvariable=var,values=options,state="readonly",width=45) if options is not None else ttk.Entry(frame,textvariable=var,width=48)
        widget.grid(row=i,column=1,sticky="ew",padx=(10,0),pady=4)
    def submit():
        try:
            action({k:v.get() for k,v in variables.items()})
        except Exception as exc:
            messagebox.showerror(title,str(exc),parent=win)
            return
        win.destroy()
        refresh()
    ttk.Button(frame,text="Guardar",command=submit).grid(row=len(fields),column=0,pady=12)
    ttk.Button(frame,text="Cancelar",command=win.destroy).grid(row=len(fields),column=1,sticky="e",pady=12)

def course_options(db):
    return {f"{a}-{b} ({state})":uid for uid,a,b,state in years(db)}

def teaching_options(db):
    return {f"{code} | {name}":uid for uid,stage,code,name,family in teachings(db)}

def new_year(parent,db,refresh):
    opts={"Sin copiar":None,**course_options(db)}
    latest=max(y[1] for y in years(db))
    dialog(parent,"Crear curso académico",[
        ("Año inicial",str(latest+1),None),("Copiar grupos de","Sin copiar",list(opts))
    ],lambda v:create_year(db,int(v["Año inicial"]),opts[v["Copiar grupos de"]]),refresh)

def choose_active(parent,db,refresh):
    opts={f"{a}-{b}":uid for uid,a,b,state in years(db) if state=="planificado"}
    if not opts:
        messagebox.showinfo("Activar curso","No hay cursos planificados.",parent=parent)
        return
    def action(v):
        if not messagebox.askyesno("Activar curso","Se cerrará el curso activo anterior sin eliminar su historial. ¿Continuar?",parent=parent):
            raise ValueError("Operación cancelada.")
        activate_year(db,opts[v["Curso"]])
    dialog(parent,"Activar curso académico",[("Curso",next(iter(opts)),list(opts))],action,refresh)

def new_teaching(parent,db,refresh):
    dialog(parent,"Nueva enseñanza",[
        ("Etapa","ESO",["ESO","BACH","FPB","FPGM","FPGS","OTRA"]),
        ("Código","",None),("Denominación","",None),("Familia profesional","",None)
    ],lambda v:create_teaching(db,v["Etapa"],v["Código"],v["Denominación"],v["Familia profesional"]),refresh)

def group_editor(parent,db,refresh,group_id=None):
    courses=course_options(db)
    teach=teaching_options(db)
    current=db.execute("SELECT curso_id,ensenanza_id,nivel,nombre,turno,programa,modalidad FROM grupos WHERE id=?",(group_id,)).fetchone() if group_id else None
    if current:
        courses={k:v for k,v in courses.items() if v==current[0]}
        default_teach=next(k for k,v in teach.items() if v==current[1])
    else:
        default_teach=next(iter(teach))
    fields=[("Curso",next(iter(courses)),list(courses)),("Enseñanza",default_teach,list(teach)),
        ("Nivel",str(current[2]) if current else "1",None),
        ("Grupo",current[3] if current else "A",None),
        ("Turno",current[4] if current else "manana",["manana","tarde","noche","otro"]),
        ("Programa",current[5] if current else "",None),("Modalidad",current[6] if current else "",None)]
    dialog(parent,"Editar grupo" if current else "Nuevo grupo",fields,
        lambda v:save_group(db,courses[v["Curso"]],teach[v["Enseñanza"]],int(v["Nivel"]),v["Grupo"],v["Turno"],v["Programa"],v["Modalidad"],group_id),refresh)

def transfer_dialog(parent,db,aid,origin,refresh):
    course=db.execute("SELECT curso_id FROM grupos WHERE id=?",(origin,)).fetchone()[0]
    opts={f"{row[0]} | "+" | ".join(map(str,row[1:])):row[0] for row in group_list(db) if row[0]!=origin and db.execute("SELECT curso_id FROM grupos WHERE id=?",(row[0],)).fetchone()[0]==course}
    if not opts:
        messagebox.showinfo("Traslado","No hay otros grupos en el mismo curso.",parent=parent)
        return
    def action(v):
        if not messagebox.askyesno("Traslado","Se cerrará la matrícula anterior el día previo al traslado, conservando el historial. ¿Continuar?",parent=parent):
            raise ValueError("Operación cancelada.")
        transfer(db,aid,origin,opts[v["Destino"]],v["Fecha efectiva (AAAA-MM-DD)"])
    dialog(parent,"Traslado de matrícula",[("Destino",next(iter(opts)),list(opts)),("Fecha efectiva (AAAA-MM-DD)","",None)],action,refresh)

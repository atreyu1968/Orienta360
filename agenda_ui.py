"""Panel de trabajo y agenda integrados. Solo datos ficticios."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date,timedelta
from academic_admin_ui import dialog
from expediente_ui import open_expediente
from navegacion import AGENDA_DESTINATIONS,go_to
from agenda import KINDS,dashboard,worklist,inbox,create_task,task_detail,reschedule,finish_task

def mount(tabs,db):
    frame=ttk.Frame(tabs,padding=12)
    tabs.insert(0,frame,text="Inicio y agenda")
    tabs.select(frame)
    controls=ttk.Frame(frame)
    controls.pack(fill="x")
    course=tk.StringVar()
    opts={}
    ttk.Label(controls,text="Curso académico:").pack(side="left")
    combo=ttk.Combobox(controls,textvariable=course,state="readonly",width=24)
    combo.pack(side="left",padx=5)
    horizon=tk.StringVar(value="30 días")
    ttk.Combobox(controls,textvariable=horizon,state="readonly",values=["Hoy","7 días","30 días","Todo"],width=12).pack(side="left",padx=5)
    closed=tk.BooleanVar(value=False)
    ttk.Checkbutton(controls,text="Incluir citas cerradas",variable=closed).pack(side="left")
    metrics=tk.StringVar()
    ttk.Label(frame,textvariable=metrics,wraplength=900,font=("Segoe UI",11,"bold")).pack(fill="x",pady=8)
    views=ttk.Notebook(frame)
    views.pack(fill="both",expand=True)
    af=ttk.Frame(views,padding=5)
    bf=ttk.Frame(views,padding=5)
    views.add(af,text="Agenda y revisiones")
    views.add(bf,text="Bandeja de pendientes")
    def tree(parent,cols,widths):
        box=ttk.Frame(parent)
        box.pack(fill="both",expand=True)
        t=ttk.Treeview(box,columns=cols,show="headings",selectmode="browse",height=8)
        for col,w in zip(cols,widths):
            t.heading(col,text=col.capitalize())
            t.column(col,width=w,minwidth=60)
        scroll=ttk.Scrollbar(box,orient="vertical",command=t.yview)
        xscroll=ttk.Scrollbar(box,orient="horizontal",command=t.xview)
        t.configure(yscrollcommand=scroll.set,xscrollcommand=xscroll.set)
        xscroll.pack(side="bottom",fill="x")
        scroll.pack(side="right",fill="y")
        t.pack(side="left",fill="both",expand=True)
        return t
    at=tree(af,("fecha","hora","tipo","cial","título","estado"),(95,65,155,105,220,100))
    bt=tree(bf,("tipo","cial","fecha","asunto","estado"),(100,115,95,260,125))
    arows={}
    brows={}
    info=tk.StringVar()
    ttk.Label(frame,textvariable=info,wraplength=900).pack(fill="x",pady=5)
    def refresh(*_):
        cid=opts.get(course.get())
        for t in (at,bt):
            t.delete(*t.get_children())
        arows.clear()
        brows.clear()
        info.set("Solo datos de prueba. Las revisiones automáticas se consultan en su expediente de origen.")
        if cid is None:
            metrics.set("Seleccione un curso.")
            return
        today=date.today()
        metrics.set("   |   ".join(f"{k}: {v}" for k,v in dashboard(db,cid,today.isoformat()).items()))
        days={"Hoy":0,"7 días":7,"30 días":30}.get(horizon.get())
        through=(today+timedelta(days=days)).isoformat() if days is not None else None
        for n,r in enumerate(worklist(db,cid,through,closed.get())):
            key=str(n)
            arows[key]=r
            at.insert("","end",iid=key,values=(r[0],r[1],r[2],r[5],r[6],r[7]),tags=("vencido",) if r[0]<today.isoformat() and r[7] not in ("realizada","cancelada") else ())
        at.tag_configure("vencido",foreground="#a12f2f")
        for n,r in enumerate(inbox(db,cid)):
            key=str(n)
            brows[key]=r
            bt.insert("","end",iid=key,values=(r[0],r[3],r[4],r[5],r[6]))
    def reload():
        old=opts.get(course.get())
        rows=db.execute("SELECT id,inicio,fin,estado FROM cursos_academicos ORDER BY inicio DESC").fetchall()
        opts.clear()
        opts.update({f"{a}-{b} ({state})":cid for cid,a,b,state in rows})
        combo.configure(values=list(opts))
        active=next((cid for cid,a,b,state in rows if state=="activo"),None)
        chosen=next((k for k,v in opts.items() if v==(old if old in opts.values() else active)),next(iter(opts),""))
        course.set(chosen)
        refresh()
    def selected_agenda():
        sel=at.selection()
        return arows.get(sel[0]) if sel else None
    def add():
        cid=opts.get(course.get())
        if cid is None:
            return
        students={"Sin alumno (departamento)":None}
        students.update({f"{cial} | {name} | #{aid}":aid for aid,cial,name in db.execute("""SELECT DISTINCT a.id,a.cial,a.nombre FROM alumnado a JOIN matriculas m ON m.alumno_id=a.id WHERE m.curso_id=? ORDER BY a.nombre""",(cid,))})
        dialog(frame,"Nueva cita o tarea ficticia",[("Fecha",date.today().isoformat(),None),("Hora HH:MM","09:00",None),
          ("Tipo",KINDS[0],list(KINDS)),("Alumno",next(iter(students)),list(students)),("Título","",None),("Nota ficticia","",None)],
          lambda v:create_task(db,cid,v["Fecha"],v["Hora HH:MM"],v["Tipo"],v["Título"],v["Nota ficticia"],students[v["Alumno"]]),refresh)
    def manual():
        r=selected_agenda()
        if not r or r[2]!="Cita / tarea":
            messagebox.showinfo("Agenda","Seleccione una cita manual. Las revisiones se gestionan desde su expediente.",parent=frame)
            return None
        return opts.get(course.get()),r[3],r
    def move():
        data=manual()
        if not data:
            return
        cid,tid,r=data
        dialog(frame,"Reprogramar cita",[("Fecha",r[0],None),("Hora",r[1],None),("Motivo","",None)],
          lambda v:reschedule(db,cid,tid,v["Fecha"],v["Hora"],v["Motivo"]),refresh)
    def finish():
        data=manual()
        if not data:
            return
        cid,tid,r=data
        dialog(frame,"Cerrar cita",[("Estado","realizada",["realizada","cancelada"]),("Motivo","",None)],
          lambda v:finish_task(db,cid,tid,v["Estado"],v["Motivo"]),refresh)
    def show(_=None):
        r=selected_agenda()
        if r and r[2]=="Cita / tarea":
            row,events=task_detail(db,opts[course.get()],r[3])
            info.set(row[6]+" | "+"; ".join(f"{d}: {e} — {n}" for d,e,n in events))
        elif r:
            info.set("Revisión vinculada al expediente. Abra la ficha para consultar y actualizar el registro original.")
    def open_a():
        r=selected_agenda()
        if not r:
            return
        if r[2] in AGENDA_DESTINATIONS:
            go_to(tabs,AGENDA_DESTINATIONS[r[2]])
        elif r[4] is not None:
            open_expediente(frame,db,r[4])
        else:
            messagebox.showinfo("Agenda","No hay un expediente individual asociado.",parent=frame)
    def open_b():
        sel=bt.selection()
        r=brows.get(sel[0]) if sel else None
        if r:
            open_expediente(frame,db,r[2])
    bar=ttk.Frame(af)
    bar.pack(fill="x",pady=6)
    for label,cmd in [("Nueva cita / tarea",add),("Reprogramar",move),("Cerrar cita",finish),("Abrir origen",open_a)]:
        ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
    ttk.Button(bf,text="Abrir expediente",command=open_b).pack(anchor="w",pady=6)
    ttk.Button(controls,text="Actualizar",command=reload).pack(side="right")
    at.bind("<<TreeviewSelect>>",show)
    at.bind("<Double-1>",lambda e:open_a())
    bt.bind("<Double-1>",lambda e:open_b())
    for var in (course,horizon,closed):
        var.trace_add("write",refresh)
    def on_tab(_):
        if tabs.select()==str(frame):
            reload()
    tabs.bind("<<NotebookTabChanged>>",on_tab,add="+")
    reload()

"""Interfaz de orientación vocacional con expedientes ficticios."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
from academic_admin_ui import dialog
from permisos import record
from vocacion import ROUTES,EVENTS,CODE,create,get,listing,add_event

def mount(tabs,db):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Orientación vocacional")
    ttk.Label(frame,text="Intereses, alternativas y decisiones expresadas · Solo datos ficticios · Sin recomendaciones automáticas.",wraplength=760).pack(anchor="w")
    top=ttk.Frame(frame)
    top.pack(fill="x",pady=6)
    course=tk.StringVar()
    state=tk.StringVar(value="abierto")
    search=tk.StringVar()
    opts={}
    combo=ttk.Combobox(top,textvariable=course,state="readonly",width=25)
    combo.pack(side="left")
    ttk.Combobox(top,textvariable=state,state="readonly",values=["Todos","abierto","cerrado"],width=12).pack(side="left",padx=5)
    ttk.Label(top,text="CIAL/nombre:").pack(side="left")
    ttk.Entry(top,textvariable=search,width=20).pack(side="left")
    cols=("cial","alumnado","alta","estado","revisión")
    tree=ttk.Treeview(frame,columns=cols,show="headings",height=6,selectmode="browse")
    for col,w in zip(cols,(100,240,100,100,110)):
        tree.heading(col,text=col.capitalize())
        tree.column(col,width=w,minwidth=60)
    tree.pack(fill="both",expand=True,pady=4)
    body=tk.Text(frame,height=10,wrap="word",state="disabled")
    body.pack(fill="both",expand=True,pady=4)
    cache={}
    def show(s):
        body.configure(state="normal")
        body.delete("1.0","end")
        body.insert("1.0",s)
        body.configure(state="disabled")
    def refresh(*_):
        tree.delete(*tree.get_children())
        cache.clear()
        show("")
        cid=opts.get(course.get())
        if cid is None: return
        for r in listing(db,cid,None if state.get()=="Todos" else state.get()):
            if search.get().strip().casefold() not in (" ".join(str(x or "") for x in r[2:4])).casefold(): continue
            cache[str(r[0])]=r
            tree.insert("","end",iid=str(r[0]),values=r[2:])
    def reload():
        old=opts.get(course.get())
        rows=db.execute("SELECT id,inicio,fin,estado FROM cursos_academicos ORDER BY inicio DESC").fetchall()
        opts.clear()
        opts.update({f"{a}-{b} ({s})":i for i,a,b,s in rows})
        combo.configure(values=list(opts))
        active=next((i for i,a,b,s in rows if s=="activo"),None)
        course.set(next((k for k,v in opts.items() if v==(old if old in opts.values() else active)),next(iter(opts),"")))
        refresh()
    def selected():
        sel=tree.selection()
        return cache.get(sel[0]) if sel else None
    def detail(_=None):
        r=selected()
        if not r: return
        record(db,"LECTURA_VOCACION","vocacion_demo",r[0])
        row,events=get(db,r[1],r[0])
        labels=("Curso interno","Fecha","Intereses","Preferencias","Objetivo","Responsable","Estado","Revisión")
        show("\n".join(f"{k}: {v or 'Sin consignar'}" for k,v in zip(labels,row))+"\n\nHISTORIAL\n"+
             "\n\n".join(f"{d} | {k} | {route or '—'}\n{note}\nAcuerdos: {agreement or '—'}" for d,k,route,note,agreement,_ in events))
    def add():
        cid=opts.get(course.get())
        if cid is None: return
        students={f"{c} | {a}, {n} | #{i}":i for i,c,n,a in db.execute("""SELECT DISTINCT s.id,s.cial,s.nombre,s.apellidos FROM alumnado s JOIN matriculas m ON m.alumno_id=s.id WHERE m.curso_id=? ORDER BY s.apellidos,s.nombre""",(cid,))}
        if not students: return
        dialog(frame,"Nuevo plan de orientación ficticio",[("Alumno",next(iter(students)),list(students)),("Fecha",date.today().isoformat(),None),("Intereses expresados","",None),("Preferencias expresadas","",None),("Objetivo del plan","",None),("Responsable","FICTICIO PROFESIONAL",None),("Próxima revisión","",None)],
            lambda v:create(db,students[v["Alumno"]],cid,v["Fecha"],v["Intereses expresados"],v["Preferencias expresadas"],v["Objetivo del plan"],v["Responsable"],v["Próxima revisión"]),refresh)
    def event():
        r=selected()
        if not r: return
        dialog(frame,"Actuación vocacional ficticia",[("Fecha",date.today().isoformat(),None),("Actuación",EVENTS[0],list(EVENTS)),("Itinerario","Sin seleccionar",["Sin seleccionar",*ROUTES]),("Información y valoración","",None),("Acuerdos / próximos pasos","",None),("Nueva fecha (solo reprogramación)","",None)],
          lambda v:add_event(db,r[1],r[0],v["Fecha"],v["Actuación"],v["Información y valoración"],v["Acuerdos / próximos pasos"],"" if v["Itinerario"]=="Sin seleccionar" else v["Itinerario"],v["Nueva fecha (solo reprogramación)"]),refresh)
    def open_student():
        r=selected()
        if r:
            from expediente_ui import open_expediente
            open_expediente(frame,db,r[1])
    def report():
        r=selected()
        if not r: return
        from informes import new_report,fields
        cid=opts[course.get()]
        def action(v):
            rid=new_report(db,r[1],cid,v["Fecha"],CODE,{k:"" for k in fields(CODE)},guidance_id=r[0])
            messagebox.showinfo("Informe",f"Borrador {rid} creado. Abra el expediente → Informes internos para revisar y exportar.",parent=frame)
        dialog(frame,"Crear informe de orientación",[("Fecha",date.today().isoformat(),None)],action,refresh)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    for title,cmd in [("Nuevo plan",add),("Anotar actuación",event),("Crear informe",report),("Expediente",open_student),("Actualizar",reload)]:
        ttk.Button(bar,text=title,command=cmd).pack(side="left",padx=3)
    tree.bind("<<TreeviewSelect>>",detail)
    for v in (course,state,search): v.trace_add("write",refresh)
    tabs.bind("<<NotebookTabChanged>>",lambda e:reload() if tabs.select()==str(frame) else None,add="+")
    reload()

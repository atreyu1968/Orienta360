"""Interfaz reservada de seguimiento. No es un asistente de evaluación del riesgo."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
import webbrowser
from academic_admin_ui import dialog
from permisos import record
from protocolos import SOURCES,DECREE,STATES,EVENTS,ROLES,create,get,listing,add_event

def mount(tabs,db,allow_network=True):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Protocolos reservados")
    ttk.Label(frame,text="Solo datos ficticios. El registro no activa ni cierra protocolos oficiales. Ante una urgencia real, aplicar inmediatamente el procedimiento del centro y llamar al 112 cuando corresponda.",wraplength=800).pack(anchor="w",pady=4)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    course=tk.StringVar()
    state=tk.StringVar(value="seguimiento")
    opts={}
    combo=ttk.Combobox(bar,textvariable=course,state="readonly",width=25)
    combo.pack(side="left",padx=4)
    ttk.Combobox(bar,textvariable=state,state="readonly",values=["Todos",*STATES],width=16).pack(side="left")
    cols=("referencia interna","fecha","estado","revisión")
    tree=ttk.Treeview(frame,columns=cols,show="headings",selectmode="browse",height=6)
    for c,w in zip(cols,(150,110,130,110)):
        tree.heading(c,text=c.capitalize())
        tree.column(c,width=w)
    tree.pack(fill="both",expand=True,pady=5)
    body=tk.Text(frame,height=9,wrap="word",state="disabled")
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
        if cid is None:
            return
        for r in listing(db,cid,None if state.get()=="Todos" else state.get()):
            cache[str(r[0])]=r
            tree.insert("","end",iid=str(r[0]),values=(f"Registro {r[0]}",r[4],r[5],r[6]),tags=("vencido",) if r[6] and r[6]<date.today().isoformat() and r[5]!="cerrado" else ())
        tree.tag_configure("vencido",foreground="#a12f2f")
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
        if not r:
            return
        record(db,"LECTURA_PROTOCOLO","protocolos_demo",r[0])
        row,events=get(db,r[1],r[0])
        show(f"CIAL ficticio: {r[2]}\n"+ "\n".join(f"{k}: {v or 'No consta'}" for k,v in zip(("Curso interno","Fecha","Procedimiento","Fuente pública","Versión consultada","Referencia","Responsable","Estado interno","Próxima revisión","Fundamento"),row))+
         "\n\nACTUACIONES REGISTRADAS\n"+"\n".join(f"{d} | {k} | {o} | {ref} | {n}" for d,k,o,ref,n,*_ in events))
    def add():
        cid=opts.get(course.get())
        if cid is None:
            return
        students={f"{c} | {a}, {n} | #{i}":i for i,c,n,a in db.execute("""SELECT DISTINCT s.id,s.cial,s.nombre,s.apellidos FROM alumnado s JOIN matriculas m ON m.alumno_id=s.id WHERE m.curso_id=? ORDER BY s.apellidos,s.nombre""",(cid,))}
        if not students:
            return
        dialog(frame,"Constancia auxiliar ficticia",[
          ("Alumno",next(iter(students)),list(students)),("Fecha",date.today().isoformat(),None),
          ("Procedimiento",next(iter(SOURCES)),list(SOURCES)),("Referencia DEMO-","DEMO-",None),
          ("Función responsable","Orientación",list(ROLES)),("Versión oficial consultada","",None),
          ("Revisión opcional","",None),("Fundamento del plazo","",None)],
          lambda v:create(db,students[v["Alumno"]],cid,v["Fecha"],v["Procedimiento"],v["Referencia DEMO-"],v["Función responsable"],v["Versión oficial consultada"],v["Revisión opcional"],v["Fundamento del plazo"]),refresh)
    def event():
        r=selected()
        if not r:
            return
        dialog(frame,"Registrar actuación ficticia",[
          ("Fecha",date.today().isoformat(),None),("Actuación",EVENTS[0],list(EVENTS)),
          ("Función responsable","Orientación",list(ROLES)),("Referencia DEMO-","DEMO-",None),
          ("Nota administrativa ficticia","",None),("Revisión (solo programación)","",None),("Fundamento","",None)],
          lambda v:add_event(db,r[1],r[0],v["Fecha"],v["Actuación"],v["Función responsable"],v["Referencia DEMO-"],v["Nota administrativa ficticia"],v["Revisión (solo programación)"],v["Fundamento"]),refresh)
    def source():
        if not allow_network:return
        r=selected()
        if r and messagebox.askyesno("Fuente oficial","Abrir fuente pública, sin transmitir información del expediente.",parent=frame):
            webbrowser.open(SOURCES[r[3]])
    def law():
        if not allow_network:return
        if messagebox.askyesno("Normativa","Abrir el Decreto 169/2026 en el BOC.",parent=frame):
            webbrowser.open(DECREE)
    buttons=ttk.Frame(frame)
    buttons.pack(fill="x")
    for label,cmd in [("Nuevo registro",add),("Anotar actuación",event),("Fuente oficial",source),("Decreto 169/2026",law),("Actualizar",reload)]:
        ttk.Button(buttons,text=label,command=cmd,state="disabled" if not allow_network and cmd in (source,law) else "normal").pack(side="left",padx=3)
    for v in (course,state):
        v.trace_add("write",refresh)
    tree.bind("<<TreeviewSelect>>",detail)
    tabs.bind("<<NotebookTabChanged>>",lambda e:reload() if tabs.select()==str(frame) else None,add="+")
    reload()

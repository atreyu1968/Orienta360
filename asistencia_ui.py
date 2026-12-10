"""Interfaz de seguimiento de asistencia, exclusivamente ficticia."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
import webbrowser
from academic_admin_ui import dialog
from permisos import record
from asistencia import KINDS,EVENTS,SOURCE,INDEX,create,get,listing,add_event

def mount(tabs,db):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Absentismo y continuidad")
    ttk.Label(frame,text="Seguimiento del orientador · Solo datos ficticios · No sustituye Pincel eKade ni las comunicaciones oficiales.",wraplength=800).pack(anchor="w")
    top=ttk.Frame(frame)
    top.pack(fill="x",pady=6)
    course=tk.StringVar()
    state=tk.StringVar(value="abierto")
    opts={}
    combo=ttk.Combobox(top,textvariable=course,state="readonly",width=25)
    combo.pack(side="left")
    ttk.Combobox(top,textvariable=state,state="readonly",values=["Todos","abierto","cerrado"],width=12).pack(side="left",padx=5)
    search=tk.StringVar()
    ttk.Label(top,text="CIAL/nombre:").pack(side="left")
    ttk.Entry(top,textvariable=search,width=20).pack(side="left")
    tree=ttk.Treeview(frame,columns=("cial","alumnado","tipo","estado","revisión"),show="headings",height=6,selectmode="browse")
    for k,w in zip(("cial","alumnado","tipo","estado","revisión"),(100,190,205,80,100)):
        tree.heading(k,text=k.capitalize())
        tree.column(k,width=w,minwidth=60)
    tree.pack(fill="both",expand=True,pady=4)
    body=tk.Text(frame,height=9,wrap="word",state="disabled")
    body.pack(fill="both",expand=True,pady=5)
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
            tree.insert("","end",iid=str(r[0]),values=(*r[2:5],r[6],r[7]),tags=("vencido",) if r[7] and r[7]<date.today().isoformat() and r[6]=="abierto" else ())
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
        if not r: return
        record(db,"LECTURA_ASISTENCIA","asistencia_casos_demo",r[0])
        row,events=get(db,r[1],r[0])
        lines=[" | ".join(str(x or "—") for x in row)]
        for d,k,n,a,start,end,total,absent,source,rev in events:
            lines.append(f"{d} · {k}\n{n}\nAcuerdos: {a or '—'}")
            if total is not None:
                lines.append(f"{start} a {end}: {absent}/{total} sesiones injustificadas ({100*absent/total:.1f} %). Fuente: {source}. Dato descriptivo, no clasificación oficial.")
        show("\n\n".join(lines))
    def add():
        cid=opts.get(course.get())
        if cid is None: return
        students={f"{c} | {a}, {n} | #{i}":i for i,c,n,a in db.execute("""SELECT DISTINCT s.id,s.cial,s.nombre,s.apellidos FROM alumnado s JOIN matriculas m ON m.alumno_id=s.id WHERE m.curso_id=? ORDER BY s.apellidos,s.nombre""",(cid,))}
        if not students: return
        dialog(frame,"Nuevo seguimiento ficticio",[("Alumno",next(iter(students)),list(students)),("Fecha",date.today().isoformat(),None),("Tipo",KINDS[0],list(KINDS)),("Origen de derivación","Tutoría",None),("Objetivo","",None),("Responsable","FICTICIO PROFESIONAL",None),("Próxima revisión","",None)],
            lambda v:create(db,students[v["Alumno"]],cid,v["Fecha"],v["Tipo"],v["Origen de derivación"],v["Objetivo"],v["Responsable"],v["Próxima revisión"]),refresh)
    def event():
        r=selected()
        if not r: return
        choices=[k for k in EVENTS if k!="Revisión de asistencia"]
        dialog(frame,"Actuación de seguimiento ficticia",[("Fecha",date.today().isoformat(),None),("Actuación",choices[0],choices),("Nota","",None),("Acuerdos","",None),("Nueva fecha (solo reprogramación)","",None)],
          lambda v:add_event(db,r[1],r[0],v["Fecha"],v["Actuación"],v["Nota"],v["Acuerdos"],v["Nueva fecha (solo reprogramación)"]),refresh)
    def attendance():
        r=selected()
        if not r: return
        dialog(frame,"Resumen de asistencia ficticio",[("Fecha de revisión",date.today().isoformat(),None),("Desde","",None),("Hasta","",None),("Sesiones computadas","",None),("Injustificadas","",None),("Fuente DEMO-","DEMO-",None),("Nota","",None)],
          lambda v:add_event(db,r[1],r[0],v["Fecha de revisión"],"Revisión de asistencia",v["Nota"],start=v["Desde"],end=v["Hasta"],total=int(v["Sesiones computadas"]),unjustified=int(v["Injustificadas"]),source=v["Fuente DEMO-"]),refresh)
    def open_student():
        r=selected()
        if r:
            from expediente_ui import open_expediente
            open_expediente(frame,db,r[1])
    def source(url):
        if messagebox.askyesno("Fuente pública","Abrir normativa en navegador sin enviar datos de expedientes.",parent=frame): webbrowser.open(url)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    for title,cmd in [("Nuevo seguimiento",add),("Anotar actuación",event),("Resumen asistencia",attendance),("Expediente",open_student),("Actualizar",reload)]:
        ttk.Button(bar,text=title,command=cmd).pack(side="left",padx=3)
    links=ttk.Frame(frame)
    links.pack(fill="x")
    ttk.Button(links,text="Decreto 174/2018",command=lambda:source(SOURCE)).pack(side="left")
    ttk.Button(links,text="Instrucciones oficiales",command=lambda:source(INDEX)).pack(side="left")
    tree.bind("<<TreeviewSelect>>",detail)
    for v in (course,state,search): v.trace_add("write",refresh)
    tabs.bind("<<NotebookTabChanged>>",lambda e:reload() if tabs.select()==str(frame) else None,add="+")
    reload()

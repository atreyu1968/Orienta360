"""Plan de acción tutorial y coordinación: interfaz de demostración."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
from academic_admin_ui import dialog
from permisos import record
import tutoria as t

def mount(tabs,db):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Tutoría y coordinación")
    ttk.Label(frame,text="Acción tutorial y coordinación · Exclusivamente datos ficticios",font=("Segoe UI",12,"bold")).pack(anchor="w")
    top=ttk.Frame(frame)
    top.pack(fill="x",pady=5)
    course=tk.StringVar()
    opts={}
    combo=ttk.Combobox(top,textvariable=course,state="readonly",width=28)
    combo.pack(side="left")
    views=ttk.Notebook(frame)
    views.pack(fill="both",expand=True)
    af=ttk.Frame(views,padding=5)
    ef=ttk.Frame(views,padding=5)
    cf=ttk.Frame(views,padding=5)
    views.add(af,text="Acción tutorial")
    views.add(ef,text="Directorio")
    views.add(cf,text="Coordinación externa")
    def table(parent,cols,widths):
        box=ttk.Frame(parent)
        box.pack(fill="both",expand=True)
        tree=ttk.Treeview(box,columns=cols,show="headings",height=6,selectmode="browse")
        for c,w in zip(cols,widths):
            tree.heading(c,text=c.capitalize())
            tree.column(c,width=w,minwidth=60)
        scroll=ttk.Scrollbar(box,orient="vertical",command=tree.yview)
        scroll.pack(side="right",fill="y")
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left",fill="both",expand=True)
        return tree
    at=table(af,("fecha","tipo","título","grupo","estado"),(95,150,210,90,90))
    et=table(ef,("tipo","nombre","contacto","nota"),(120,200,130,220))
    ct=table(cf,("fecha","entidad","ámbito","revisión"),(100,220,150,100))
    info=tk.Text(frame,height=7,wrap="word",state="disabled")
    info.pack(fill="both",expand=True,pady=5)
    def show(s):
        info.configure(state="normal")
        info.delete("1.0","end")
        info.insert("1.0",s)
        info.configure(state="disabled")
    def refresh(*_):
        for tree in (at,et,ct):
            tree.delete(*tree.get_children())
        show("")
        cid=opts.get(course.get())
        for r in t.entities(db):
            et.insert("","end",iid=str(r[0]),values=r[1:])
        if cid is not None:
            for r in t.activities(db,cid):
                at.insert("","end",iid=str(r[0]),values=r[1:])
            for r in t.coordinations(db,cid):
                ct.insert("","end",iid=str(r[0]),values=r[1:])
    def reload():
        old=opts.get(course.get())
        rows=db.execute("SELECT id,inicio,fin,estado FROM cursos_academicos ORDER BY inicio DESC").fetchall()
        opts.clear()
        opts.update({f"{a}-{b} ({s})":i for i,a,b,s in rows})
        combo.configure(values=list(opts))
        active=next((i for i,a,b,s in rows if s=="activo"),None)
        course.set(next((k for k,v in opts.items() if v==(old if old in opts.values() else active)),next(iter(opts),"")))
        refresh()
    def selected(tree):
        sel=tree.selection()
        return int(sel[0]) if sel else None
    def add_activity():
        cid=opts.get(course.get())
        if cid is None: return
        groups={"Departamento / centro":None}
        groups.update({f"{n}.º {e} | {g} | #{i}":i for i,n,e,g in db.execute("""SELECT g.id,g.nivel,e.nombre,g.nombre
          FROM grupos g JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE g.curso_id=? ORDER BY e.nombre,g.nivel,g.nombre""",(cid,))})
        dialog(frame,"Nueva actividad ficticia",[("Fecha prevista",date.today().isoformat(),None),("Tipo",t.KINDS[0],list(t.KINDS)),
          ("Grupo",next(iter(groups)),list(groups)),("Título","",None),("Objetivo","",None),("Responsable","FICTICIO PROFESIONAL",None),("Recursos","",None)],
          lambda v:t.create_activity(db,cid,v["Fecha prevista"],v["Tipo"],v["Título"],v["Objetivo"],v["Responsable"],v["Recursos"],groups[v["Grupo"]]),refresh)
    def finish_activity():
        cid=opts.get(course.get()); i=selected(at)
        if cid is None or i is None: return
        dialog(frame,"Evaluar o cancelar actividad",[("Fecha",date.today().isoformat(),None),("Estado","realizada",["realizada","cancelada"]),
          ("Valoración / motivo","",None),("Participaciones (opcional)","",None)],
          lambda v:t.finish(db,cid,i,v["Fecha"],v["Estado"],v["Valoración / motivo"],int(v["Participaciones (opcional)"]) if v["Participaciones (opcional)"] else None),refresh)
    def add_entity():
        dialog(frame,"Entidad de prueba",[("Tipo",t.ENTITIES[0],list(t.ENTITIES)),("Nombre","FICTICIO ",None),("Contacto DEMO-","",None),("Nota","",None)],
          lambda v:t.add_entity(db,v["Tipo"],v["Nombre"],v["Contacto DEMO-"],v["Nota"]),refresh)
    def add_coordination():
        cid=opts.get(course.get())
        if cid is None: return
        entities={f"{n} | #{i}":i for i,_,n,_,_ in t.entities(db)}
        if not entities:
            messagebox.showinfo("Directorio","Cree primero una entidad ficticia.",parent=frame)
            return
        students={"Institucional, sin alumno":None}
        students.update({f"{c} | {a}, {n} | #{i}":i for i,c,n,a in db.execute("""SELECT DISTINCT s.id,s.cial,s.nombre,s.apellidos FROM alumnado s
          JOIN matriculas m ON m.alumno_id=s.id WHERE m.curso_id=? ORDER BY s.apellidos,s.nombre""",(cid,))})
        dialog(frame,"Coordinación ya realizada (ficticia)",[("Fecha",date.today().isoformat(),None),("Entidad",next(iter(entities)),list(entities)),
          ("Ámbito",next(iter(students)),list(students)),("Finalidad","",None),("Medio","Reunión",None),("Acuerdos","",None),
          ("Responsable","FICTICIO PROFESIONAL",None),("Revisión opcional","",None)],
          lambda v:t.coordinate(db,cid,v["Fecha"],entities[v["Entidad"]],v["Finalidad"],v["Medio"],v["Acuerdos"],v["Responsable"],students[v["Ámbito"]],v["Revisión opcional"]),refresh)
    def finish_coordination():
        cid=opts.get(course.get()); i=selected(ct)
        if cid is None or i is None: return
        dialog(frame,"Constancia de revisión",[("Fecha",date.today().isoformat(),None),("Acuerdos de seguimiento","",None)],
          lambda v:t.complete_review(db,cid,i,v["Fecha"],v["Acuerdos de seguimiento"]),refresh)
    def detail_activity(_=None):
        cid=opts.get(course.get()); i=selected(at)
        if cid is None or i is None: return
        record(db,"LECTURA_TUTORIA","tutoria_demo",i)
        r,events=t.activity(db,cid,i)
        show("\n".join(f"{k}: {v or '—'}" for k,v in zip(("ID","Grupo interno","Fecha prevista","Tipo","Título","Objetivo","Responsable","Recursos","Estado"),r))+
             "\n"+"\n".join(f"{d} | {s} | {n} | Participaciones: {a if a is not None else 'No consta'}" for d,s,n,a in events))
    def detail_coordination(_=None):
        cid=opts.get(course.get()); i=selected(ct)
        if cid is None or i is None: return
        record(db,"LECTURA_COORDINACION","coordinacion_demo",i)
        r=t.coordination(db,cid,i)
        show("\n".join(f"{k}: {v if v is not None else '—'}" for k,v in zip(("Fecha","Entidad","ID alumno (reservado)","Finalidad","Medio","Acuerdos","Responsable","Revisión"),r)))
    def bar(parent,buttons):
        row=ttk.Frame(parent)
        row.pack(fill="x",pady=4)
        for label,cmd in buttons: ttk.Button(row,text=label,command=cmd).pack(side="left",padx=3)
    bar(af,[("Nueva actividad",add_activity),("Evaluar / cancelar",finish_activity)])
    bar(ef,[("Nueva entidad ficticia",add_entity)])
    bar(cf,[("Registrar coordinación",add_coordination),("Completar revisión",finish_coordination)])
    ttk.Button(top,text="Actualizar",command=reload).pack(side="left",padx=5)
    at.bind("<<TreeviewSelect>>",detail_activity)
    ct.bind("<<TreeviewSelect>>",detail_coordination)
    views.bind("<<NotebookTabChanged>>",lambda e:show(""))
    course.trace_add("write",refresh)
    tabs.bind("<<NotebookTabChanged>>",lambda e:reload() if tabs.select()==str(frame) else None,add="+")
    reload()

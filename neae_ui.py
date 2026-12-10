"""Censo auxiliar local: consulta y gestión desde el escritorio de orientación."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
from academic_admin_ui import dialog
from neae import STATES,listing,get,create,update,reports,measures
from permisos import record

def mount(tabs,db):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Censo NEAE")
    ttk.Label(frame,text="Censo auxiliar reservado · SOLO DATOS FICTICIOS · No equivale al censo oficial.",wraplength=730).pack(anchor="w")
    top=ttk.Frame(frame)
    top.pack(fill="x",pady=6)
    course=tk.StringVar()
    state=tk.StringVar(value="Todos")
    search=tk.StringVar()
    opts={}
    combo=ttk.Combobox(top,textvariable=course,state="readonly",width=24)
    combo.pack(side="left",padx=3)
    ttk.Combobox(top,textvariable=state,state="readonly",values=["Todos",*STATES],width=23).pack(side="left",padx=3)
    ttk.Label(top,text="CIAL/nombre:").pack(side="left")
    ttk.Entry(top,textvariable=search,width=20).pack(side="left",padx=3)
    box=ttk.Frame(frame)
    box.pack(fill="both",expand=True)
    table=ttk.Treeview(box,columns=("cial","alumnado","curso","estado","revision"),show="headings",selectmode="browse",height=7)
    for k,w in zip(("cial","alumnado","curso","estado","revision"),(105,195,100,180,105)):
        table.heading(k,text=k.capitalize())
        table.column(k,width=w,minwidth=60)
    scroll=ttk.Scrollbar(box,orient="vertical",command=table.yview)
    scroll.pack(side="right",fill="y")
    table.configure(yscrollcommand=scroll.set)
    table.pack(side="left",fill="both",expand=True)
    view=tk.Text(frame,height=8,wrap="word",state="disabled")
    view.pack(fill="both",expand=True,pady=5)
    cache={}
    def show(text):
        view.configure(state="normal")
        view.delete("1.0","end")
        view.insert("1.0",text)
        view.configure(state="disabled")
    def refresh(*_):
        table.delete(*table.get_children())
        cache.clear()
        show("")
        cid=opts.get(course.get())
        if cid is None:
            return
        q=search.get().casefold().strip()
        for row in listing(db,cid,state=None if state.get()=="Todos" else state.get()):
            if q not in (" ".join(str(x or "") for x in row[2:4])).casefold():
                continue
            nid,aid,cial,name,year,status,revision,*_=row
            cache[str(nid)]=row
            table.insert("","end",iid=str(nid),values=(cial,name,year,status,revision),
              tags=("vencido",) if revision and revision<date.today().isoformat() and status!="cerrado" else ())
        table.tag_configure("vencido",foreground="#a12f2f")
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
        sel=table.selection()
        return cache.get(sel[0]) if sel else None
    def detail(_=None):
        row=selected()
        if not row:
            return
        nid,aid=row[:2]
        record(db,"LECTURA_NEAE","neae_demo",nid)
        r,events=get(db,aid,nid)
        m=measures(db,aid,nid)
        labels=("Curso interno","Fecha de alta","Estado","Informe interno","Referencia externa","Necesidades educativas registradas","Respuesta educativa","Responsable","Revisión","Fundamento del plazo")
        show("\n".join(f"{k}: {v or 'No consta'}" for k,v in zip(labels,r))+
          "\n\nMEDIDAS DEL ALUMNO EN EL CURSO (no necesariamente vinculadas al informe)\n"+
          "\n".join(f"#{i} · {k} · {s} · {d or 'Sin revisión'}" for i,k,s,d in m)+
          "\n\nHISTORIAL\n"+"\n".join(f"{e[0]} · {e[1]} · {e[2]}" for e in events))
    def edit_form(aid,cid,day,nid=None):
        row=get(db,aid,nid)[0] if nid is not None else (cid,day,"pendiente_documentacion",None,"","","","FICTICIO PROFESIONAL",None,"")
        if row[2]=="cerrado":
            messagebox.showinfo("Censo","El registro está cerrado.",parent=frame)
            return
        options={"Sin informe interno":None}
        options.update({f"#{i} | {d} | {k}":i for i,d,k in reports(db,aid,day)})
        initial=next((k for k,v in options.items() if v==row[3]),next(iter(options)))
        fields=[("Fecha",day,None),("Estado",row[2],list(STATES if nid is not None else STATES[:-1])),
          ("Informe de prueba",initial,list(options)),("Referencia externa DEMO-",row[4],None),
          ("Necesidades educativas",row[5],None),("Respuesta educativa",row[6],None),
          ("Responsable",row[7],None),("Próxima revisión",row[8] or "",None),("Fundamento del plazo",row[9],None)]
        if nid is not None:
            fields.append(("Nota de revisión o cierre","",None))
        def action(v):
            args=(v["Estado"],options[v["Informe de prueba"]],v["Referencia externa DEMO-"],v["Necesidades educativas"],v["Respuesta educativa"],v["Responsable"],v["Próxima revisión"],v["Fundamento del plazo"])
            if nid is None:
                create(db,aid,cid,v["Fecha"],*args)
            else:
                update(db,aid,nid,v["Fecha"],v["Nota de revisión o cierre"],*args)
        dialog(frame,"Seguimiento NEAE ficticio",fields,action,refresh)
    def add():
        cid=opts.get(course.get())
        if cid is None:
            return
        students={f"{c} | {a}, {n} | #{i}":i for i,c,n,a in db.execute("""SELECT DISTINCT s.id,s.cial,s.nombre,s.apellidos FROM alumnado s JOIN matriculas m ON m.alumno_id=s.id WHERE m.curso_id=? ORDER BY s.apellidos,s.nombre""",(cid,))}
        if not students:
            return
        chosen={}
        def pick(v):
            chosen.update(aid=students[v["Alumno"]],day=v["Fecha"])
        dialog(frame,"Seleccionar expediente",[("Alumno",next(iter(students)),list(students)),("Fecha",date.today().isoformat(),None)],pick,lambda:edit_form(chosen["aid"],cid,chosen["day"]))
    def edit():
        r=selected()
        if r:
            edit_form(r[1],opts[course.get()],date.today().isoformat(),r[0])
    def open_student():
        r=selected()
        if r:
            from expediente_ui import open_expediente
            open_expediente(frame,db,r[1])
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    for title,cmd in [("Alta de seguimiento",add),("Revisar / cerrar",edit),("Abrir expediente",open_student),("Actualizar",reload)]:
        ttk.Button(bar,text=title,command=cmd).pack(side="left",padx=3)
    table.bind("<<TreeviewSelect>>",detail)
    for v in (course,state,search):
        v.trace_add("write",refresh)
    tabs.bind("<<NotebookTabChanged>>",lambda e:reload() if tabs.select()==str(frame) else None,add="+")
    reload()

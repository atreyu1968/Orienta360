"""Ficha individual y actuaciones de demostración."""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from permisos import record
from expediente import search,courses_for,timeline,new_action,detail,follow_up,KINDS
from academic_demo import history
from academic_admin_ui import dialog
from solicitudes_ui import mount as mount_requests
from informes_ui import mount as mount_reports
from configuracion_ui import mount_student
from diversidad_ui import mount as mount_measures

def open_expediente(parent,db,initial=None):
    win=tk.Toplevel(parent)
    win.title("Orienta360 | Expediente individual (DEMO)")
    win.geometry("1000x630")
    win.minsize(720,500)
    area=ttk.Frame(win,padding=12)
    area.pack(fill="both",expand=True)
    ttk.Label(area,text="Solo datos ficticios. No registrar información personal ni clínica.").pack(anchor="w")
    top=ttk.Frame(area)
    top.pack(fill="x",pady=8)
    query=tk.StringVar()
    ttk.Label(top,text="Buscar por CIAL o nombre:").pack(side="left")
    ttk.Entry(top,textvariable=query,width=26).pack(side="left",padx=5)
    options={}
    student=tk.StringVar()
    students=ttk.Combobox(top,textvariable=student,state="readonly")
    students.pack(side="left",fill="x",expand=True)
    header=tk.StringVar()
    ttk.Label(area,textvariable=header,font=("Segoe UI",13,"bold")).pack(anchor="w",pady=4)
    tabs=ttk.Notebook(area)
    tabs.pack(fill="both",expand=True)
    hist=ttk.Frame(tabs,padding=8)
    actions=ttk.Frame(tabs,padding=8)
    tabs.add(hist,text="Historial académico")
    tabs.add(actions,text="Actuaciones y seguimiento")
    def table(frame,cols,widths):
        box=ttk.Frame(frame)
        box.pack(fill="both",expand=True)
        t=ttk.Treeview(box,columns=cols,show="headings",selectmode="browse",height=8)
        for c,w in zip(cols,widths):
            t.heading(c,text=c.capitalize())
            t.column(c,width=w,minwidth=60)
        bar=ttk.Scrollbar(box,orient="vertical",command=t.yview)
        t.configure(yscrollcommand=bar.set)
        bar.pack(side="right",fill="y")
        t.pack(side="left",fill="both",expand=True)
        return t
    ht=table(hist,("curso","enseñanza","nivel","grupo","alta","baja"),(110,200,60,60,100,100))
    filterrow=ttk.Frame(actions)
    filterrow.pack(fill="x",pady=(0,8))
    course=tk.StringVar(value="Todos")
    courseopts={"Todos":None}
    ttk.Label(filterrow,text="Curso académico:").pack(side="left")
    chooser=ttk.Combobox(filterrow,textvariable=course,state="readonly",values=["Todos"])
    chooser.pack(side="left",padx=6)
    at=table(actions,("curso","fecha","tipo","estado","objetivo","revisión"),(100,100,175,90,220,100))
    detailtext=tk.Text(actions,height=6,wrap="word",state="disabled")
    detailtext.pack(fill="x",pady=6)
    def set_detail(text):
        detailtext.configure(state="normal")
        detailtext.delete("1.0","end")
        detailtext.insert("1.0",text)
        detailtext.configure(state="disabled")
    def selected():
        return options.get(student.get())
    def refresh_actions(*_):
        at.delete(*at.get_children())
        set_detail("")
        aid=selected()
        if aid is not None:
            for row in timeline(db,aid,courseopts.get(course.get())):
                at.insert("","end",iid=str(row[0]),values=row[1:])
    def refresh_student(*_):
        aid=selected()
        ht.delete(*ht.get_children())
        courseopts.clear()
        courseopts["Todos"]=None
        if aid is None:
            header.set("Seleccione un alumno de prueba.")
        else:
            record(db,"LECTURA_EXPEDIENTE","alumnado",aid)
            header.set(student.get())
            for row in history(db,aid):
                ht.insert("","end",values=(*row[:5],row[5] or ""))
            courseopts.update({f"{a}-{b} ({state})":cid for cid,a,b,state in courses_for(db,aid)})
        chooser.configure(values=list(courseopts))
        course.set("Todos")
        refresh_actions()
        refresh_requests()
        refresh_reports()
        refresh_profile()
        refresh_measures()
    def refresh_search(*_):
        old=selected() if initial is None or student.get() else initial
        options.clear()
        options.update({f"{r[1] or 'Provisional'} | {r[3]}, {r[2]}":r[0] for r in search(db,query.get())})
        students.configure(values=list(options))
        student.set(next((k for k,v in options.items() if v==old),next(iter(options),"")))
        refresh_student()
    def show_detail(_=None):
        sel=at.selection()
        aid=selected()
        if not sel or aid is None:
            return
        row,notes=detail(db,aid,int(sel[0]))
        text=f"{row[0]} · {row[1]} · {row[2]}\nObjetivo: {row[3] or 'Registro anterior sin detalle'}\nResumen: {row[4] or ''}\nAcuerdos: {row[5] or ''}\nRevisión: {row[6] or 'Sin programar'}"
        for day,note in notes:
            text+=f"\n{day} · {note}"
        set_detail(text)
    def add():
        aid=selected()
        choices={f"{a}-{b}":cid for cid,a,b,state in courses_for(db,aid) if state=="activo"} if aid is not None else {}
        if not choices:
            messagebox.showinfo("Actuación","No hay matrícula en el curso activo.",parent=win)
            return
        key=next(iter(choices))
        dialog(win,"Nueva actuación ficticia",[
            ("Curso",key,list(choices)),("Fecha AAAA-MM-DD",date.today().isoformat(),None),
            ("Tipo",KINDS[0],list(KINDS)),("Objetivo","",None),("Resumen","",None),
            ("Acuerdos","",None),("Revisión AAAA-MM-DD (opcional)","",None)
        ],lambda v:new_action(db,aid,choices[v["Curso"]],v["Fecha AAAA-MM-DD"],v["Tipo"],v["Objetivo"],v["Resumen"],v["Acuerdos"],v["Revisión AAAA-MM-DD (opcional)"]),refresh_actions)
    def follow():
        aid=selected()
        sel=at.selection()
        if aid is None or not sel:
            messagebox.showinfo("Seguimiento","Seleccione una actuación.",parent=win)
            return
        iid=int(sel[0])
        dialog(win,"Seguimiento ficticio",[("Fecha AAAA-MM-DD",date.today().isoformat(),None),("Nota","",None),("Cerrar actuación","No",["No","Sí"]),("Cambiar próxima revisión","No",["No","Sí"]),("Próxima fecha (vacía para retirar)","",None)],
               lambda v:follow_up(db,aid,iid,v["Fecha AAAA-MM-DD"],v["Nota"],v["Cerrar actuación"]=="Sí",v["Próxima fecha (vacía para retirar)"] if v["Cambiar próxima revisión"]=="Sí" else None),refresh_actions)
    bar=ttk.Frame(actions)
    bar.pack(fill="x")
    ttk.Button(bar,text="Nueva actuación",command=add).pack(side="left")
    ttk.Button(bar,text="Añadir seguimiento / cerrar",command=follow).pack(side="left",padx=6)
    ttk.Button(area,text="Cerrar expediente",command=win.destroy).pack(anchor="e",pady=(8,0))
    at.bind("<<TreeviewSelect>>",show_detail)
    refresh_requests=mount_requests(tabs,db,selected,refresh_actions)
    refresh_reports=mount_reports(tabs,db,selected)
    refresh_profile=mount_student(tabs,db,selected)
    refresh_measures=mount_measures(tabs,db,selected)
    course.trace_add("write",refresh_actions)
    student.trace_add("write",refresh_student)
    query.trace_add("write",refresh_search)
    refresh_search()
    tabs.select(actions)

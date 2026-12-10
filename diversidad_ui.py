"""Pestaña de apoyos educativos ficticios; no es un procedimiento oficial."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
from academic_admin_ui import dialog
from expediente import courses_for
from diversidad import TYPES,RESULTS,TRANSITIONS,create_measure,review_measure,listing,detail

def mount(tabs,db,selected):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Medidas educativas")
    ttk.Label(frame,text="Registro auxiliar de prueba. No acredita NEAE ni autoriza adaptaciones o programas.",wraplength=730).pack(anchor="w",pady=4)
    state=tk.StringVar(value="Todas")
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    ttk.Label(bar,text="Estado:").pack(side="left")
    ttk.Combobox(bar,textvariable=state,values=["Todas",*TRANSITIONS],state="readonly").pack(side="left",padx=5)
    box=ttk.Frame(frame)
    box.pack(fill="both",expand=True,pady=5)
    cols=("curso","fecha","tipo","estado","revisión")
    t=ttk.Treeview(box,columns=cols,show="headings",selectmode="browse",height=6)
    for c,w in zip(cols,(100,95,250,120,100)):
        t.heading(c,text=c.capitalize())
        t.column(c,width=w,minwidth=60)
    scroll=ttk.Scrollbar(box,orient="vertical",command=t.yview)
    t.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y")
    t.pack(side="left",fill="both",expand=True)
    view=tk.Text(frame,height=9,wrap="word",state="disabled")
    view.pack(fill="both",expand=True,pady=5)
    def show(text):
        view.configure(state="normal")
        view.delete("1.0","end")
        view.insert("1.0",text)
        view.configure(state="disabled")
    def refresh(*_):
        t.delete(*t.get_children())
        show("")
        aid=selected()
        if aid is not None:
            for r in listing(db,aid,state=None if state.get()=="Todas" else state.get()):
                t.insert("","end",iid=str(r[0]),values=r[3:])
    def current():
        sel=t.selection()
        aid=selected()
        return (aid,int(sel[0])) if sel and aid is not None else None
    def display(_=None):
        pair=current()
        if not pair:
            return
        r,notes=detail(db,*pair)
        labels=("Fecha","Tipo","Barreras","Objetivos","Acciones","Responsable","Referencia curricular o FEOE","Próxima revisión","Estado")
        show("\n".join(f"{k}: {v or 'Sin indicar'}" for k,v in zip(labels,r))+
             "\n\nHISTORIAL\n"+"\n".join(f"{d} | {s} | {result} | {note} | próxima: {nxt or '—'}" for d,s,result,note,nxt in notes))
    def add():
        aid=selected()
        opts={f"{a}-{b}":cid for cid,a,b,s in courses_for(db,aid) if s=="activo"} if aid is not None else {}
        if not opts:
            messagebox.showinfo("Medidas","Seleccione alumnado con matrícula en el curso activo.",parent=frame)
            return
        dialog(frame,"Nueva propuesta ficticia",[
          ("Curso",next(iter(opts)),list(opts)),("Fecha",date.today().isoformat(),None),
          ("Tipo",TYPES[0],list(TYPES)),("Barreras observadas","",None),("Objetivos","",None),
          ("Acciones","",None),("Responsable de prueba","FICTICIO PROFESIONAL",None),
          ("Referencia módulo/RA/CE o FEOE","",None),("Revisión opcional AAAA-MM-DD","",None)],
          lambda v:create_measure(db,aid,opts[v["Curso"]],v["Fecha"],v["Tipo"],v["Barreras observadas"],v["Objetivos"],v["Acciones"],v["Responsable de prueba"],v["Referencia módulo/RA/CE o FEOE"],v["Revisión opcional AAAA-MM-DD"]),refresh)
    def review():
        pair=current()
        if not pair:
            return
        r,_=detail(db,*pair)
        opts=TRANSITIONS[r[8]]
        if not opts:
            messagebox.showinfo("Medidas","La medida está cerrada.",parent=frame)
            return
        dialog(frame,"Revisión ficticia",[
          ("Fecha",date.today().isoformat(),None),("Estado",opts[0],list(opts)),
          ("Resultado",RESULTS[0],list(RESULTS)),("Justificación y evidencias","",None),
          ("Próxima revisión AAAA-MM-DD","",None)],
          lambda v:review_measure(db,*pair,v["Fecha"],v["Estado"],v["Resultado"],v["Justificación y evidencias"],v["Próxima revisión AAAA-MM-DD"]),refresh)
    buttons=ttk.Frame(frame)
    buttons.pack(fill="x")
    ttk.Button(buttons,text="Nueva propuesta",command=add).pack(side="left")
    ttk.Button(buttons,text="Registrar revisión / estado",command=review).pack(side="left",padx=6)
    ttk.Button(buttons,text="Actualizar",command=refresh).pack(side="left")
    t.bind("<<TreeviewSelect>>",display)
    state.trace_add("write",refresh)
    return refresh

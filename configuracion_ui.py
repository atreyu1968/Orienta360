"""Interfaz de configuración y fichas auxiliares. Solo datos de prueba."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
from academic_admin_ui import dialog
from expediente import courses_for
from configuracion import centre,save_centre,profile,save_profile,age_at,COMPETENCIAS,LEVELS,add_competencies,competencies,add_reference,references

def mount_centre(tabs,db):
    frame=ttk.Frame(tabs,padding=18)
    tabs.add(frame,text="Configuración")
    ttk.Label(frame,text="Configuración institucional ficticia",font=("Segoe UI",15,"bold")).pack(anchor="w",pady=8)
    labels=("Centro","Código de prueba","Municipio","EOEP","Profesional de prueba")
    vars=[tk.StringVar() for _ in labels]
    for label,var in zip(labels,vars):
        row=ttk.Frame(frame)
        row.pack(fill="x",pady=5)
        ttk.Label(row,text=label,width=25).pack(side="left")
        ttk.Entry(row,textvariable=var).pack(side="left",fill="x",expand=True)
    def reload():
        for var,value in zip(vars,centre(db)):
            var.set(value)
    def save():
        try:
            save_centre(db,*(v.get() for v in vars))
            reload()
            messagebox.showinfo("Configuración","Configuración ficticia guardada.",parent=frame)
        except Exception as exc:
            messagebox.showerror("Configuración",str(exc),parent=frame)
    ttk.Button(frame,text="Guardar configuración",command=save).pack(anchor="w",pady=10)
    ttk.Label(frame,text="La identificación del profesional no es una credencial de autenticación.",wraplength=650).pack(anchor="w")
    reload()

def mount_student(tabs,db,selected):
    data=ttk.Frame(tabs,padding=10)
    comp=ttk.Frame(tabs,padding=10)
    ref=ttk.Frame(tabs,padding=10)
    tabs.add(data,text="Identificación")
    tabs.add(comp,text="Competencias ESO")
    tabs.add(ref,text="Referentes ESO")
    info=tk.StringVar()
    ttk.Label(data,textvariable=info,wraplength=700).pack(anchor="w",pady=8)
    ttk.Label(data,text="Solo datos ficticios. La edad se calcula a la fecha de consulta.").pack(anchor="w")
    def tree(frame,cols,widths):
        box=ttk.Frame(frame)
        box.pack(fill="both",expand=True,pady=5)
        t=ttk.Treeview(box,columns=cols,show="headings",height=6,selectmode="browse")
        for c,w in zip(cols,widths):
            t.heading(c,text=c.capitalize())
            t.column(c,width=w,minwidth=45)
        scroll=ttk.Scrollbar(box,orient="vertical",command=t.yview)
        scroll.pack(side="right",fill="y")
        t.configure(yscrollcommand=scroll.set)
        t.pack(side="left",fill="both",expand=True)
        return t
    ttk.Label(comp,text="Ficha auxiliar ESO: valoración manual, sin cálculo de idoneidad.",wraplength=720).pack(anchor="w")
    ct=tree(comp,("curso","fecha",*COMPETENCIAS),(100,100,*([65]*8)))
    ttk.Label(ref,text="Referentes por materia: anotaciones educativas auxiliares, no acta oficial.").pack(anchor="w")
    rt=tree(ref,("curso","fecha","materia","referente"),(100,100,170,300))
    detail=tk.StringVar()
    ttk.Label(ref,textvariable=detail,wraplength=720).pack(anchor="w",pady=6)
    note=tk.StringVar()
    ttk.Label(comp,textvariable=note,wraplength=720).pack(anchor="w",pady=6)
    def refresh():
        aid=selected()
        for t in (ct,rt):
            t.delete(*t.get_children())
        detail.set("")
        note.set("")
        info.set("Seleccione un alumno de prueba.")
        if aid is None:
            return
        try:
            a,b,birth=profile(db,aid)
        except ValueError:
            return
        age=age_at(birth,date.today().isoformat()) if birth else None
        info.set(f"Primer apellido: {a}\nSegundo apellido: {b or 'No consta'}\nNacimiento: {birth or 'No consta'}\nEdad: {age if age is not None else 'No consta'}")
        for i,c,d,levels,o in competencies(db,aid):
            ct.insert("","end",iid=str(i),values=(c,d,*(levels[k] for k in COMPETENCIAS)))
        for i,c,d,m,r,e in references(db,aid):
            rt.insert("","end",iid=str(i),values=(c,d,m,r))
    def edit():
        aid=selected()
        if aid is None:
            return
        a,b,birth=profile(db,aid)
        dialog(data,"Identificación ficticia",[("Primer apellido",a,None),("Segundo apellido",b,None),("Nacimiento AAAA-MM-DD",birth or "",None)],
               lambda v:save_profile(db,aid,v["Primer apellido"],v["Segundo apellido"],v["Nacimiento AAAA-MM-DD"]),refresh)
    def course_options(aid):
        return {f"{a}-{b}":cid for cid,a,b,s in courses_for(db,aid) if s=="activo"} if aid is not None else {}
    def add_comp():
        aid=selected()
        opts=course_options(aid)
        if not opts:
            messagebox.showinfo("Competencias","Seleccione alumnado del curso activo.",parent=comp)
            return
        fields=[("Curso",next(iter(opts)),list(opts)),("Fecha",date.today().isoformat(),None)]
        fields.extend((k,"",list(LEVELS)) for k in COMPETENCIAS)
        fields.append(("Observación ficticia","",None))
        dialog(comp,"Valoración auxiliar ESO",fields,lambda v:add_competencies(db,aid,opts[v["Curso"]],v["Fecha"],{k:v[k] for k in COMPETENCIAS},v["Observación ficticia"]),refresh)
    def add_ref():
        aid=selected()
        opts=course_options(aid)
        if not opts:
            return
        dialog(ref,"Referente curricular ficticio",[("Curso",next(iter(opts)),list(opts)),("Fecha",date.today().isoformat(),None),
          ("Materia","",None),("Referente","",None),("Evidencia","",None)],
          lambda v:add_reference(db,aid,opts[v["Curso"]],v["Fecha"],v["Materia"],v["Referente"],v["Evidencia"]),refresh)
    def show_ref(_=None):
        sel=rt.selection()
        aid=selected()
        row=next((r for r in references(db,aid) if sel and str(r[0])==sel[0]),None) if aid is not None else None
        detail.set("Evidencia: "+row[5] if row else "")
    def show_comp(_=None):
        sel=ct.selection()
        aid=selected()
        row=next((r for r in competencies(db,aid) if sel and str(r[0])==sel[0]),None) if aid is not None else None
        note.set(row[4] if row else "")
    ttk.Button(data,text="Editar identificación",command=edit).pack(anchor="w",pady=8)
    ttk.Button(comp,text="Registrar valoración",command=add_comp).pack(anchor="w")
    ttk.Button(ref,text="Añadir referente",command=add_ref).pack(anchor="w")
    rt.bind("<<TreeviewSelect>>",show_ref)
    ct.bind("<<TreeviewSelect>>",show_comp)
    return refresh

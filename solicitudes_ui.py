"""Pestañas de tramitación de solicitudes, familiares y adjuntos de demostración."""
import tkinter as tk
from tkinter import ttk,messagebox
from datetime import date
from permisos import record
from academic_admin_ui import dialog
from expediente import courses_for
from solicitudes import (requests,request_events,new_request,transition,TRANSITIONS,
    ORIGINS,PRIORITIES,representatives,add_representative,attachments,add_sample_attachment,read_attachment)

def mount(tabs,db,selected,refresh_actions):
    req=ttk.Frame(tabs,padding=8)
    fam=ttk.Frame(tabs,padding=8)
    docs=ttk.Frame(tabs,padding=8)
    tabs.add(req,text="Solicitudes")
    tabs.add(fam,text="Representantes")
    tabs.add(docs,text="Adjuntos de prueba")
    def table(frame,cols,widths):
        box=ttk.Frame(frame)
        box.pack(fill="both",expand=True)
        t=ttk.Treeview(box,columns=cols,show="headings",selectmode="browse",height=7)
        for col,w in zip(cols,widths):
            t.heading(col,text=col.capitalize())
            t.column(col,width=w,minwidth=60)
        bar=ttk.Scrollbar(box,orient="vertical",command=t.yview)
        t.configure(yscrollcommand=bar.set)
        bar.pack(side="right",fill="y")
        t.pack(side="left",fill="both",expand=True)
        return t
    filterbar=ttk.Frame(req)
    filterbar.pack(fill="x",pady=(0,5))
    state=tk.StringVar(value="Todas")
    ttk.Label(filterbar,text="Estado:").pack(side="left")
    ttk.Combobox(filterbar,state="readonly",textvariable=state,values=["Todas",*TRANSITIONS]).pack(side="left",padx=5)
    rt=table(req,("curso","fecha","origen","prioridad","estado"),(110,110,150,110,145))
    ft=table(fam,("nombre","vínculo","representación"),(220,130,150))
    dt=table(docs,("curso","fecha","documento","bytes","sha256"),(100,100,170,70,230))
    notes=tk.Text(req,height=6,wrap="word",state="disabled")
    notes.pack(fill="x",pady=6)
    def write_notes(text):
        notes.configure(state="normal")
        notes.delete("1.0","end")
        notes.insert("1.0",text)
        notes.configure(state="disabled")
    def current_rows():
        aid=selected()
        return requests(db,aid,status=None if state.get()=="Todas" else state.get()) if aid is not None else []
    def refresh(*_):
        for t in (rt,ft,dt):
            t.delete(*t.get_children())
        write_notes("")
        aid=selected()
        if aid is None:
            return
        for row in current_rows():
            rt.insert("","end",iid=str(row[0]),values=row[3:8])
        for row in representatives(db,aid):
            ft.insert("","end",iid=str(row[0]),values=row[1:])
        for row in attachments(db,aid):
            dt.insert("","end",iid=str(row[0]),values=(*row[1:5],row[5][:20]+"…"))
    def active(aid):
        return {f"{a}-{b}":cid for cid,a,b,s in courses_for(db,aid) if s=="activo"} if aid is not None else {}
    def selected_request():
        sel=rt.selection()
        return next((r for r in current_rows() if sel and str(r[0])==sel[0]),None)
    def detail(_=None):
        row=selected_request()
        if row:
            content="Motivo: "+row[8]+"\n"
            content+="\n".join(f"{d} | {s} | {n}" for d,s,n in request_events(db,selected(),row[0]))
            write_notes(content)
    def add_req():
        aid=selected()
        choices=active(aid)
        if not choices:
            messagebox.showinfo("Solicitud","No hay curso activo para el alumno.",parent=req)
            return
        dialog(req,"Solicitud ficticia",[
            ("Curso",next(iter(choices)),list(choices)),("Fecha",date.today().isoformat(),None),
            ("Origen",ORIGINS[0],list(ORIGINS)),("Motivo","Motivo ficticio de ejemplo",None),
            ("Prioridad","Ordinaria",list(PRIORITIES))
        ],lambda v:new_request(db,aid,choices[v["Curso"]],v["Fecha"],v["Origen"],v["Motivo"],v["Prioridad"]),refresh)
    def change():
        aid=selected()
        row=selected_request()
        if not row or not TRANSITIONS[row[7]]:
            messagebox.showinfo("Tramitación","Seleccione una solicitud que no esté finalizada.",parent=req)
            return
        opts=TRANSITIONS[row[7]]
        acts={"Sin actuación":None}
        if "en_intervencion" in opts:
            for i,day,kind in db.execute("""SELECT i.id,i.fecha,i.categoria FROM intervenciones i JOIN solicitudes s
                 ON s.alumno_id=i.alumno_id AND s.curso_id=i.curso_id
                 WHERE s.id=? AND i.estado='abierta' AND i.fecha>=s.fecha ORDER BY i.fecha,i.id""",(row[0],)):
                acts[f"{i} | {day} | {kind}"]=i
        dialog(req,"Tramitar solicitud",[
            ("Estado",opts[0],list(opts)),("Fecha",date.today().isoformat(),None),
            ("Nota","Nota ficticia",None),("Vincular actuación","Sin actuación",list(acts))
        ],lambda v:transition(db,aid,row[0],v["Fecha"],v["Estado"],v["Nota"],acts[v["Vincular actuación"]]),refresh)
    def add_family():
        aid=selected()
        if aid is None:
            return
        dialog(fam,"Representante ficticio",[
            ("Nombre","FICTICIO REPRESENTANTE",None),("Vínculo","Tutor legal",["Madre","Padre","Tutor legal","Otro"]),
            ("Representación","pendiente",["pendiente","verificada","no_acreditada"])
        ],lambda v:add_representative(db,aid,v["Nombre"],v["Vínculo"],v["Representación"]),refresh)
    def add_doc():
        aid=selected()
        choices=active(aid)
        if not choices:
            messagebox.showinfo("Documento","No hay curso activo para el alumno.",parent=docs)
            return
        dialog(docs,"Añadir documento ficticio",[
            ("Curso",next(iter(choices)),list(choices)),("Fecha",date.today().isoformat(),None)
        ],lambda v:add_sample_attachment(db,aid,choices[v["Curso"]],v["Fecha"]),refresh)
    def read_doc():
        sel=dt.selection()
        aid=selected()
        if sel and aid is not None:
            try:
                record(db,"LECTURA_ADJUNTO","adjuntos",int(sel[0]))
                payload=read_attachment(db,aid,int(sel[0]))
                messagebox.showinfo("Contenido de ejemplo",payload.decode("utf-8"),parent=docs)
            except Exception:
                messagebox.showerror("Documento","No se pudo verificar el documento.",parent=docs)
    def buttons(frame,items):
        bar=ttk.Frame(frame)
        bar.pack(fill="x",pady=(6,0))
        for name,cmd in items:
            ttk.Button(bar,text=name,command=cmd).pack(side="left",padx=3)
    buttons(req,[("Nueva solicitud",add_req),("Tramitar / vincular actuación",change),("Actualizar",refresh)])
    buttons(fam,[("Añadir representante ficticio",add_family)])
    buttons(docs,[("Generar adjunto de ejemplo",add_doc),("Verificar y consultar",read_doc)])
    ttk.Label(docs,text="Solo genera texto ficticio en memoria. No importa archivos ni los exporta a disco.",wraplength=700).pack(anchor="w",pady=6)
    rt.bind("<<TreeviewSelect>>",detail)
    state.trace_add("write",refresh)
    return refresh

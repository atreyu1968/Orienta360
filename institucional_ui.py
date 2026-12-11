"""Plan anual, informes periódicos y memoria: interfaz local de demostración."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from datetime import date
from pathlib import Path
from exportacion_segura import export_root,default_name,destination,write_export
from permisos import record
from academic_admin_ui import dialog
from institucional import MODELS,keys,create_document,listing,get,save,preview,render
from redaccion_ui import open_assistant
from informe_guiado_ui import open_wizard
from trazabilidad import institutional_meta
from trazabilidad_ui import open_review

def mount(tabs,db):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Plan y memoria")
    ttk.Label(frame,text="Documentación institucional auxiliar · Solo datos ficticios",font=("Segoe UI",13,"bold")).pack(anchor="w")
    top=ttk.Frame(frame)
    top.pack(fill="x",pady=6)
    course=tk.StringVar()
    opts={}
    combo=ttk.Combobox(top,textvariable=course,state="readonly",width=27)
    combo.pack(side="left")
    table=ttk.Treeview(frame,columns=("modelo","desde","hasta","estado","revision"),show="headings",selectmode="browse",height=7)
    for c,w in zip(("modelo","desde","hasta","estado","revision"),(270,100,100,100,70)):
        table.heading(c,text=c.capitalize())
        table.column(c,width=w,minwidth=60)
    table.pack(fill="both",expand=True,pady=6)
    def refresh(*_):
        table.delete(*table.get_children())
        cid=opts.get(course.get())
        if cid is not None:
            for i,k,a,b,s,r in listing(db,cid):
                table.insert("","end",iid=str(i),values=(MODELS[k][0],a,b,s,r))
    def reload():
        old=opts.get(course.get())
        rows=db.execute("SELECT id,inicio,fin,estado FROM cursos_academicos ORDER BY inicio DESC").fetchall()
        opts.clear()
        opts.update({f"{a}-{b} ({s})":i for i,a,b,s in rows})
        combo.configure(values=list(opts))
        active=next((i for i,a,b,s in rows if s=="activo"),None)
        course.set(next((k for k,v in opts.items() if v==(old if old in opts.values() else active)),next(iter(opts),"")))
        refresh()
    def current():
        sel=table.selection()
        cid=opts.get(course.get())
        return (cid,int(sel[0])) if sel and cid is not None else None
    def add():
        cid=opts.get(course.get())
        if cid is None:
            return
        a,b=db.execute("SELECT inicio,fin FROM cursos_academicos WHERE id=?",(cid,)).fetchone()
        types={v[0]:k for k,v in MODELS.items()}
        dialog(frame,"Nuevo documento institucional",[("Modelo",next(iter(types)),list(types)),("Desde",f"{a}-09-01",None),("Hasta",f"{b}-08-31",None)],
          lambda v:create_document(db,cid,types[v["Modelo"]],v["Desde"],v["Hasta"]),refresh)
    def edit():
        pair=current()
        if not pair:
            return
        record(db,"LECTURA_INSTITUCIONAL","institucional_demo",pair[1])
        d=get(db,*pair)
        win=tk.Toplevel(frame)
        win.title(MODELS[d["tipo"]][0]+" · DEMOSTRACIÓN")
        win.geometry("800x650")
        win.transient(frame.winfo_toplevel())
        win.grab_set()
        ttk.Label(win,text=MODELS[d["tipo"]][0]+" | "+d["desde"]+" – "+d["hasta"]).pack(anchor="w",padx=12,pady=8)
        body=ttk.Frame(win)
        body.pack(fill="both",expand=True)
        canvas=tk.Canvas(body,highlightthickness=0)
        scroll=ttk.Scrollbar(body,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        canvas.pack(side="left",fill="both",expand=True)
        inner=ttk.Frame(canvas,padding=10)
        wid=canvas.create_window((0,0),window=inner,anchor="nw")
        inner.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(wid,width=e.width))
        widgets={}
        pending={}
        for k in keys(d["tipo"]):
            ttk.Label(inner,text=k).pack(anchor="w")
            w=tk.Text(inner,height=4,wrap="word")
            w.insert("1.0",d["contenido"]["campos"][k])
            w.pack(fill="x",pady=(0,8))
            widgets[k]=w
            if d["estado"]!="borrador":
                w.configure(state="disabled")
        stats=tk.BooleanVar(value=True)
        def provenance_panel():
            try:
                values={k:w.get("1.0","end-1c") for k,w in widgets.items()}
                meta=institutional_meta(d["contenido"],values,pending) if d["estado"]=="borrador" else d["contenido"].get("redaccion_local",{})
                display=d["contenido"].get("redaccion_local",{})|pending|meta
                open_review(win,d["contenido"],values,display)
            except ValueError as exc:messagebox.showerror("Procedencia",str(exc),parent=win)
        panel=ttk.Frame(win,padding=(8,0))
        panel.pack(fill="x")
        ttk.Button(panel,text="Procedencia e historial",command=provenance_panel).pack(side="left")
        bar=ttk.Frame(win,padding=10)
        bar.pack(fill="x")
        def store(review):
            if review and not messagebox.askyesno("Revisar","¿Cerrar la edición del documento de demostración?",parent=win):
                return
            try:
                save(db,*pair,d["revision"],{k:w.get("1.0","end-1c") for k,w in widgets.items()},review,stats.get(),narrative=pending)
                win.destroy()
                refresh()
            except Exception as exc:
                messagebox.showerror("Documento",str(exc),parent=win)
        def insert(key,text,spec):
            widgets[key].delete("1.0","end")
            widgets[key].insert("1.0",text)
            pending[key]=spec
        if d["estado"]=="borrador":
            ttk.Button(bar,text="Redacción local",command=lambda:open_assistant(win,widgets,insert)).pack(side="left",padx=5)
            ttk.Button(bar,text="Informe guiado",command=lambda:open_wizard(win,lambda:{k:w.get("1.0","end-1c") for k,w in widgets.items()},widgets,insert)).pack(side="left",padx=5)
            if d["tipo"]!="plan":
                ttk.Checkbutton(bar,text="Actualizar estadísticas al guardar",variable=stats).pack(anchor="w")
            ttk.Button(bar,text="Guardar borrador",command=lambda:store(False)).pack(side="left")
            ttk.Button(bar,text="Guardar y revisar",command=lambda:store(True)).pack(side="left",padx=5)
        ttk.Button(bar,text="Cerrar",command=win.destroy).pack(side="right")
    def show():
        pair=current()
        if not pair:
            return
        win=tk.Toplevel(frame)
        win.title("Vista previa · Documento no oficial")
        win.geometry("750x560")
        t=tk.Text(win,wrap="word")
        record(db,"LECTURA_INSTITUCIONAL","institucional_demo",pair[1])
        t.insert("1.0",preview(get(db,*pair)))
        t.configure(state="disabled")
        t.pack(fill="both",expand=True,padx=10,pady=10)
    def export(fmt):
        pair=current()
        if not pair:
            return
        try:
            d=get(db,*pair)
            if d["estado"]!="revisado":
                raise ValueError("Revise el documento antes de exportar.")
            if not messagebox.askyesno("Exportación local","Se guardará un documento ficticio sin cifrar en la carpeta local DEMO. No sincronice esta carpeta. ¿Continuar?",parent=frame):
                return
            p=filedialog.asksaveasfilename(parent=frame,initialdir=str(export_root()),defaultextension="."+fmt,initialfile=default_name(fmt),filetypes=[(fmt.upper(),"*."+fmt)])
            if not p:
                return
            destination(p,fmt)
            record(db,"EXPORTACION_INTENTO","institucional_demo",pair[1],fmt)
            data=render(d,fmt)
            write_export(p,fmt,data)
            record(db,"EXPORTACION_COMPLETADA","institucional_demo",pair[1],fmt)
            messagebox.showinfo("Exportación","Documento ficticio exportado.",parent=frame)
        except Exception as exc:
            messagebox.showerror("Documento",str(exc),parent=frame)
    ttk.Button(top,text="Actualizar cursos",command=reload).pack(side="left",padx=5)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    for label,cmd in [("Nuevo documento",add),("Abrir / editar",edit),("Vista previa",show),("PDF",lambda:export("pdf")),("DOCX",lambda:export("docx")),("ODT",lambda:export("odt"))]:
        ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
    ttk.Label(frame,text="Los indicadores son agregados por periodo, no estadísticas oficiales. El análisis y las propuestas los redacta el profesional.",wraplength=730).pack(anchor="w",pady=7)
    course.trace_add("write",refresh)
    table.bind("<Double-1>",lambda e:edit())
    tabs.bind("<<NotebookTabChanged>>",lambda e:reload() if tabs.select()==str(frame) else None,add="+")
    reload()

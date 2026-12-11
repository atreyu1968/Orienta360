"""Interfaz de informes internos de demostración."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from datetime import date
from pathlib import Path
from exportacion_segura import export_root,default_name,destination,write_export
from permisos import record
from expediente import courses_for
from academic_admin_ui import dialog
from informes import TEMPLATES,fields,new_report,listing,get,update,preview_text,render,action_sources
from catalogo import CATALOG
import formularios_aux as aux
import psicopedagogia_aux as psi
from redaccion_ui import open_assistant
from informe_guiado_ui import open_wizard
from redaccion_local import eligible
from trazabilidad import individual_meta
from trazabilidad_ui import open_review
from referente_ix_ui import open_matrix
import referente_ix_guardado as ix

def mount(tabs,db,selected):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Informes internos")
    ttk.Label(frame,text="DEMO: modelos internos no oficiales. No introducir datos reales.",wraplength=680).pack(anchor="w")
    t=ttk.Treeview(frame,columns=("fecha","modelo","estado","revision"),show="headings",height=6,selectmode="browse")
    for col,w in zip(("fecha","modelo","estado","revision"),(105,330,100,80)):
        t.heading(col,text=col.capitalize())
        t.column(col,width=w)
    t.pack(fill="both",expand=True,pady=8)
    def refresh():
        t.delete(*t.get_children())
        aid=selected()
        if aid is not None:
            for rid,day,code,state,rev in listing(db,aid):
                t.insert("","end",iid=str(rid),values=(day,code+" · "+(TEMPLATES|aux.MODELS).get(code,(code,))[0],state,rev))
    def edit_window(aid,rid):
        record(db,"LECTURA_INFORME","informes_demo",rid)
        report=get(db,aid,rid)
        win=tk.Toplevel(frame)
        win.title("Informe interno de demostración")
        win.geometry("780x640")
        win.transient(frame.winfo_toplevel())
        win.grab_set()
        ttk.Label(win,text=report["contenido"]["titulo"]+" — NO OFICIAL",font=("Segoe UI",13,"bold")).pack(pady=8)
        ttk.Label(win,text=report["contenido"]["cial"]+" | "+report["contenido"]["curso"]).pack()
        if report["codigo"] in psi.MODELS:
            ttk.Label(win,text="Solo datos ficticios. Indique No procede cuando corresponda; no invente valoraciones.",wraplength=730).pack(pady=4)
        outer=ttk.Frame(win)
        outer.pack(fill="both",expand=True)
        canvas=tk.Canvas(outer,highlightthickness=0)
        scroll=ttk.Scrollbar(outer,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        canvas.pack(side="left",fill="both",expand=True)
        body=ttk.Frame(canvas,padding=10)
        item=canvas.create_window((0,0),window=body,anchor="nw")
        body.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(item,width=e.width))
        widgets={}
        choices={}
        pending={}
        matrix_state={"subjects":None}
        if report["codigo"] in ix.VARIANTS:
            stored=report["contenido"].get("matriz_ix")
            if stored is not None:
                ix.validate_stored(report["codigo"],report["contenido"]["campos"],stored)
            matrix_state["subjects"]=stored["materias"] if stored is not None else []
        for key in fields(report["codigo"]):
            ttk.Label(body,text=key).pack(anchor="w")
            options=aux.options(report["codigo"],key) if report["codigo"] in aux.MODELS else ()
            if options:
                var=tk.StringVar(value=report["contenido"]["campos"][key])
                widget=ttk.Combobox(body,textvariable=var,values=options,state="readonly" if report["estado"]=="borrador" else "disabled")
                widget.pack(fill="x",pady=(0,5))
                choices[key]=var
                continue
            widget=tk.Text(body,height=3,wrap="word")
            widget.insert("1.0",report["contenido"]["campos"][key])
            widget.pack(fill="both",expand=True,pady=(0,5))
            widgets[key]=widget
            if report["estado"]!="borrador":
                widget.configure(state="disabled")
        def save(review=False):
            if review and not messagebox.askyesno("Revisar","¿Marcar como revisado? No podrá editarse después.",parent=win):
                return
            try:
                update(db,aid,rid,report["revision"],({k:w.get("1.0","end-1c") for k,w in widgets.items()}|{k:v.get() for k,v in choices.items()}),review,narrative=pending,matrix=matrix_state["subjects"])
                win.destroy()
                refresh()
            except Exception as exc:
                messagebox.showerror("Informe",str(exc),parent=win)
        def insert(key,text,spec):
            widgets[key].delete("1.0","end")
            widgets[key].insert("1.0",text)
            pending[key]=spec
        def provenance_panel():
            try:
                values={k:w.get("1.0","end-1c") for k,w in widgets.items()}|{k:v.get() for k,v in choices.items()}
                meta=individual_meta(db,aid,report,values,pending) if report["estado"]=="borrador" else report["contenido"].get("redaccion_local",{})
                display=report["contenido"].get("redaccion_local",{})|pending|meta
                open_review(win,report["contenido"],values,display,db,aid,report)
            except ValueError as exc:messagebox.showerror("Procedencia",str(exc),parent=win)
        panel=ttk.Frame(win,padding=(8,0))
        panel.pack(fill="x")
        ttk.Button(panel,text="Procedencia e historial",command=provenance_panel).pack(side="left")
        if report["codigo"] in ix.VARIANTS:
            count=tk.StringVar(value=f"{len(matrix_state['subjects'])} selecciones de materias")
            def apply_matrix(subjects):
                matrix_state["subjects"]=subjects
                count.set(f"{len(subjects)} selecciones de materias · pendiente de guardar")
            ttk.Button(panel,text="Matriz de referentes IX",command=lambda:open_matrix(win,report["codigo"],matrix_state["subjects"],apply_matrix,report["estado"]=="borrador")).pack(side="left",padx=5)
            ttk.Label(panel,textvariable=count).pack(side="left")
        buttons=ttk.Frame(win,padding=8)
        buttons.pack(fill="x")
        if report["estado"]=="borrador":
            if any(eligible(report["codigo"],k) for k in widgets):
                ttk.Button(buttons,text="Redacción local",command=lambda:open_assistant(win,widgets,insert,db,aid,report)).pack(side="left",padx=5)
                ttk.Button(buttons,text="Informe guiado",command=lambda:open_wizard(win,lambda:({k:w.get("1.0","end-1c") for k,w in widgets.items()}|{k:v.get() for k,v in choices.items()}),widgets,insert,db,aid,report)).pack(side="left",padx=5)
            ttk.Button(buttons,text="Guardar borrador",command=save).pack(side="left")
            ttk.Button(buttons,text="Guardar y revisar",command=lambda:save(True)).pack(side="left",padx=5)
        ttk.Button(buttons,text="Cerrar",command=win.destroy).pack(side="right")
    def add():
        aid=selected()
        courses={f"{a}-{b}":cid for cid,a,b,s in courses_for(db,aid) if s=="activo"} if aid is not None else {}
        if not courses:
            messagebox.showinfo("Informes","Seleccione un alumno con curso activo.",parent=frame)
            return
        opts={f"{k} | {v[0]}":k for k,v in TEMPLATES.items()}
        created=[]
        def action(v):
            code=opts[v["Modelo interno"]]
            created.append(new_report(db,aid,courses[v["Curso"]],v["Fecha"],code,{k:"" for k in fields(code)}))
        def after():
            refresh()
            if created:
                edit_window(aid,created[0])
        dialog(frame,"Nuevo informe interno",[("Curso",next(iter(courses)),list(courses)),("Fecha",date.today().isoformat(),None),("Modelo interno",next(iter(opts)),list(opts))],action,after)
    def from_annex():
        aid=selected()
        if aid is None:
            return
        course=db.execute("SELECT id FROM cursos_academicos WHERE estado='activo'").fetchone()
        if not course:
            return
        models={k+" | "+v[0]:k for k,v in aux.MODELS.items()}
        ratings={"Sin reutilizar":None}
        ratings.update({f"{day} | valoración #{i}":i for i,day in aux.sources(db,aid,course[0])})
        previous={"No aplicable":None}
        previous.update({f"{day} | {code} | #{i}":i for i,day,code in psi.previous_reports(db,aid)})
        created=[]
        def action(v):
            code=models[v["Anexo de referencia"]]
            created.append(new_report(db,aid,course[0],v["Fecha"],code,{k:"" for k in fields(code)},competency_id=ratings[v["Valoración ESO (3B/consejo)"]],previous_id=previous[v["Informe previo (actualización/acta)"]],reuse_references=v["Importar referentes (solo IX)"]=="Sí"))
        def after():
            refresh()
            if created:
                edit_window(aid,created[0])
        dialog(frame,"Ficha auxiliar NO OFICIAL",[("Anexo de referencia",next(iter(models)),list(models)),("Fecha",date.today().isoformat(),None),("Valoración ESO (3B/consejo)","Sin reutilizar",list(ratings)),("Informe previo (actualización/acta)","No aplicable",list(previous)),("Importar referentes (solo IX)","No",["No","Sí"])],action,after)
    def from_action():
        aid=selected()
        if aid is None:
            return
        course=db.execute("SELECT id FROM cursos_academicos WHERE estado='activo'").fetchone()
        opts={f"{day} | {kind} | #{iid}":(iid,code) for iid,day,kind,code in action_sources(db,aid,course[0])} if course else {}
        if not opts:
            messagebox.showinfo("Informes","No hay entrevistas o asesoramientos compatibles en el curso activo.",parent=frame)
            return
        created=[]
        def action(v):
            iid,code=opts[v["Actuación"]]
            created.append(new_report(db,aid,course[0],v["Fecha"],code,{k:"" for k in fields(code)},source_action=iid))
        def after():
            refresh()
            if created:
                edit_window(aid,created[0])
        dialog(frame,"Crear borrador desde actuación",[("Actuación",next(iter(opts)),list(opts)),("Fecha",date.today().isoformat(),None)],action,after)
    def current():
        sel=t.selection()
        aid=selected()
        return (aid,int(sel[0])) if sel and aid is not None else None
    def edit():
        pair=current()
        if pair:
            edit_window(*pair)
    def show():
        pair=current()
        if not pair:
            return
        record(db,"LECTURA_INFORME","informes_demo",pair[1])
        report=get(db,*pair)
        win=tk.Toplevel(frame)
        win.title("Previsualización — modelo no oficial")
        win.geometry("700x540")
        box=tk.Text(win,wrap="word")
        box.insert("1.0",preview_text(report))
        box.configure(state="disabled")
        box.pack(fill="both",expand=True,padx=12,pady=12)
    def export(fmt):
        pair=current()
        if not pair:
            return
        report=get(db,*pair)
        if report["estado"]!="revisado":
            messagebox.showinfo("Exportar","Revise el informe antes de exportar.",parent=frame)
            return
        if not messagebox.askyesno("Exportación en claro","El documento ficticio se guardará SIN CIFRAR fuera de la base. Solo se admite la carpeta local de exportaciones DEMO. No sincronice esta carpeta. ¿Continuar?",parent=frame):
            return
        try:
            path=filedialog.asksaveasfilename(parent=frame,initialdir=str(export_root()),defaultextension="."+fmt,initialfile=default_name(fmt),filetypes=[(fmt.upper(),"*."+fmt)])
        except (ValueError,OSError) as exc:
            messagebox.showerror("Exportación","Carpeta local no disponible.",parent=frame)
            return
        if not path:
            return
        try:
            destination(path,fmt)
            record(db,"EXPORTACION_INTENTO","informes_demo",pair[1],fmt)
            payload=render(report,fmt)
            write_export(path,fmt,payload)
            record(db,"EXPORTACION_COMPLETADA","informes_demo",pair[1],fmt)
            messagebox.showinfo("Exportación","Archivo ficticio generado.",parent=frame)
        except Exception as exc:
            messagebox.showerror("Exportación","No se pudo exportar. Use la carpeta local DEMO y un nombre neutro nuevo.",parent=frame)
    def visual_annex():
        pair=current()
        if not pair:
            return
        try:
            from anexo_visual import load_original,render as render_visual
            from anexos_acuerdo_visual import load_original as load_agreement,render as render_agreement
            from consentimiento_visual import load_original as load_consent,render as render_consent
            from originales import root_path
            import pypdfium2 as pdfium
            from PIL import ImageTk
            report=get(db,*pair)
            record(db,"LECTURA_INFORME","informes_demo",pair[1])
            code=report["codigo"].removeprefix("AUX-")
            if code=="DIV-3B":
                data,digest=load_original(root_path())
                payload=render_visual(data,digest,report)
            elif code in ("DIV-3A","DIV-3C"):
                data,digest=load_agreement(root_path(),code)
                payload=render_agreement(data,digest,report)
            elif code=="EOEP-VIII":
                data,digest=load_consent(root_path())
                payload=render_consent(data,digest,report)
            else:raise ValueError("Seleccione una ficha auxiliar 3A, 3B, 3C o VIII revisada.")
            doc=pdfium.PdfDocument(payload)
            try:
                page=doc[0]
                try:
                    bitmap=page.render(scale=1.5)
                    try:
                        im=bitmap.to_pil().copy()
                    finally:
                        bitmap.close()
                finally:
                    page.close()
            finally:
                doc.close()
        except Exception as exc:
            messagebox.showerror("Prueba visual de anexo",str(exc),parent=frame)
            return
        win=tk.Toplevel(frame)
        win.title("Anexo "+code.removeprefix("DIV-").removeprefix("EOEP-")+" · Prueba visual ficticia · NO OFICIAL")
        win.geometry("920x680")
        win.transient(frame.winfo_toplevel())
        win.grab_set()
        ttk.Label(win,text="Compruebe TODOS los campos y las casillas. Si la plantilla ha cambiado o hay solapamientos, no exporte.",wraplength=840).pack(padx=10,pady=5)
        outer=ttk.Frame(win)
        outer.pack(fill="both",expand=True)
        surface=tk.Canvas(outer,background="#ddd")
        scroll=ttk.Scrollbar(outer,orient="vertical",command=surface.yview)
        scroll.pack(side="right",fill="y")
        surface.configure(yscrollcommand=scroll.set)
        surface.pack(side="left",fill="both",expand=True)
        photo=ImageTk.PhotoImage(im,master=win)
        surface.create_image(0,0,image=photo,anchor="nw")
        surface.image=photo
        surface.configure(scrollregion=(0,0,im.width,im.height))
        confirmed=tk.BooleanVar(value=False)
        ttk.Checkbutton(win,text="He comprobado la ubicación y legibilidad; es una copia ficticia no oficial.",variable=confirmed).pack(anchor="w",padx=10)
        def save_visual():
            if not confirmed.get():
                return
            if not messagebox.askyesno("Exportación en claro","Guardar una prueba ficticia SIN CIFRAR y sin firma. ¿Continuar?",parent=win):
                return
            try:
                path=filedialog.asksaveasfilename(parent=win,initialdir=str(export_root()),defaultextension=".pdf",initialfile=default_name("pdf"),filetypes=[("PDF","*.pdf")])
            except (ValueError,OSError):
                messagebox.showerror("Exportación","Carpeta local no disponible.",parent=win)
                return
            if not path:
                return
            try:
                destination(path,"pdf")
                record(db,"EXPORTACION_INTENTO","informes_demo",pair[1],"pdf")
                write_export(path,"pdf",payload)
                record(db,"EXPORTACION_COMPLETADA","informes_demo",pair[1],"pdf")
                messagebox.showinfo("Exportación","Prueba visual guardada. No válida para tramitación.",parent=win)
            except Exception as exc:
                messagebox.showerror("Exportación","No se pudo exportar. Use la carpeta local DEMO y un nombre neutro nuevo.",parent=win)
        buttons=ttk.Frame(win,padding=6)
        buttons.pack(fill="x")
        save_btn=ttk.Button(buttons,text="Guardar prueba PDF",command=save_visual,state="disabled")
        save_btn.pack(side="left")
        confirmed.trace_add("write",lambda *_:save_btn.configure(state="normal" if confirmed.get() else "disabled"))
        ttk.Button(buttons,text="Cerrar",command=win.destroy).pack(side="right")
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    for i,(label,cmd) in enumerate([("Nuevo informe",add),("Anexo auxiliar",from_annex),("Desde actuación",from_action),("Abrir / editar",edit),("Vista previa",show),("PDF",lambda:export("pdf")),("Word",lambda:export("docx")),("ODT / Writer",lambda:export("odt"))]):
        ttk.Button(bar,text=label,command=cmd).grid(row=i//4,column=i%4,sticky="ew",padx=3,pady=3)
    for i in range(4): bar.columnconfigure(i,weight=1)
    ttk.Button(frame,text="Prueba visual anexos 3A / 3B / 3C / VIII (PDF)",command=visual_annex).pack(anchor="w",pady=4)
    t.bind("<Double-1>",lambda e:edit())
    return refresh

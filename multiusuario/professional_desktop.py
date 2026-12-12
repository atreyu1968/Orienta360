"""Escritorio profesional DEMO. Sin almacenamiento de expedientes en disco."""
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from client import RevisionConflict
from document_library_ui import open_library
from report_export import preview as document_preview, export_file, FORMATS, document_bytes
from pdf_viewer import mount_viewer
from print_windows import local_printers,print_pdf
from structured_reports import TITLES,BY_TITLE,VALUES,empty_payload,validate_payload,TEMPLATES,AUX_TEMPLATES,PREVIOUS_REQUIRED,PREVIOUS_TYPES,field_values

def open_desktop(parent,client):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Escritorio profesional DEMO")
    win.geometry("1080x620")
    win.minsize(760,480)
    win.transient(parent)
    win.grab_set()
    outer=ttk.Frame(win,padding=16)
    outer.pack(fill="both",expand=True)
    status=tk.StringVar(win,value="Identifíquese con su cuenta profesional.")
    ttk.Label(outer,text="Orienta360 · Profesional",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(outer,text="Solo datos ficticios · "+client.url).pack(anchor="w",pady=4)
    ttk.Label(outer,textvariable=status,wraplength=950).pack(anchor="w",pady=6)
    body=ttk.Frame(outer)
    body.pack(fill="both",expand=True)
    results=queue.Queue()
    busy=False
    signed=False
    last=time.monotonic()
    generation=0
    controls=[]
    def wipe():
        nonlocal generation
        generation+=1
        for child in body.winfo_children():
            child.destroy()
        controls.clear()
    def activity(_=None):
        nonlocal last
        last=time.monotonic()
    def set_busy(value):
        nonlocal busy
        busy=value
        for control in controls:
            if control.winfo_exists():
                control.configure(state="disabled" if value else "normal")
    def run(action,done,on_conflict=None):
        if busy:
            return
        set_busy(True)
        current=generation
        def worker():
            try:
                results.put((True,action()))
            except RevisionConflict:
                results.put((None,None))
            except Exception:
                results.put((False,None))
        def poll():
            try:
                ok,value=results.get_nowait()
            except queue.Empty:
                win.after(100,poll)
                return
            set_busy(False)
            if current!=generation:
                return
            if ok:
                activity()
                done(value)
            elif ok is None and on_conflict is not None:
                on_conflict()
            else:
                lock("Acceso no disponible. Inicie sesión nuevamente.")
        threading.Thread(target=worker,daemon=True).start()
        win.after(100,poll)
    def lock(reason):
        nonlocal signed
        signed=False
        wipe()
        status.set(reason)
        # Ocultar los datos antes de intentar revocar la sesión remota.
        def logout():
            try:
                client.logout()
            except Exception:
                pass
        run(logout,lambda _:login_screen())
    def login_screen():
        nonlocal signed
        signed=False
        wipe()
        ttk.Label(body,text="Usuario profesional").pack(anchor="w",pady=(12,3))
        username=ttk.Entry(body,width=40)
        username.pack(anchor="w")
        ttk.Label(body,text="Contraseña").pack(anchor="w",pady=(12,3))
        password=ttk.Entry(body,width=40,show="•")
        password.pack(anchor="w")
        def submit():
            user,secret=username.get().strip(),password.get()
            password.delete(0,"end")
            if not user or not secret:
                status.set("Introduzca usuario y contraseña.")
                return
            status.set("Comprobando identidad…")
            def authenticate():
                client.login(user,secret)
                return client.list_expedients()
            run(authenticate,lambda data:workspace(data,user))
        button=ttk.Button(body,text="Iniciar sesión",command=submit)
        button.pack(anchor="w",pady=12)
        controls.extend((username,password,button))
        password.bind("<Return>",lambda _:submit())
        username.focus_set()
    def workspace(initial,user):
        nonlocal signed
        signed=True
        wipe()
        status.set("Sesión iniciada: "+user)
        bar=ttk.Frame(body)
        bar.pack(fill="x",pady=4)
        ttk.Button(bar,text="Biblioteca documental",command=lambda:open_library(win)).pack(side="right")
        panes=ttk.Panedwindow(body,orient="horizontal")
        panes.pack(fill="both",expand=True)
        left,right=ttk.Frame(panes,padding=6),ttk.Frame(panes,padding=6)
        panes.add(left,weight=1)
        panes.add(right,weight=2)
        ttk.Label(left,text="Mis expedientes").pack(anchor="w")
        ttk.Label(right,text="Informes del expediente").pack(anchor="w")
        students=ttk.Treeview(left,columns=("cial","name","access"),show="headings",selectmode="browse")
        reports=ttk.Treeview(right,columns=("title","year","state","access"),show="headings",selectmode="browse")
        for tree,columns in ((students,(("cial","CIAL",105),("name","Alumno ficticio",160),("access","Permiso",80))),
                (reports,(("title","Informe",180),("year","Curso",85),("state","Estado",85),("access","Permiso",80)))):
            for col,label,width in columns:
                tree.heading(col,text=label)
                tree.column(col,width=width,minwidth=60)
            tree.pack(fill="both",expand=True)
        detail=ttk.Label(right,text="",wraplength=480)
        detail.pack(fill="x",pady=8)
        editor=ttk.Frame(right)
        editor.pack(fill="x",pady=4)
        draft=tk.StringVar(win,value="A")
        loaded=None
        report_permissions={}
        finalize_permissions={}
        student_permissions={}
        def reset_editor():
            nonlocal loaded
            loaded=None
            draft.set("A")
            for widget in editor.winfo_children():
                widget.destroy()
        next_students=None
        next_reports=None
        current_student=None
        def clear(tree):
            children=tree.get_children()
            if children:
                tree.delete(*children)
        def show_students(data):
            nonlocal next_students,current_student,next_reports
            clear(students)
            clear(reports)
            reset_editor()
            student_permissions.clear()
            detail.configure(text="")
            current_student=next_reports=None
            for item in data["items"]:
                student_permissions[item["id"]]=item["editar"]
                students.insert("","end",iid=str(item["id"]),values=(item["cial"] or "",item["nombre"]+" "+item["apellidos"],"Edición" if item["editar"] else "Lectura"))
            next_students=data["next"]
        def show_reports(data):
            nonlocal next_reports
            clear(reports)
            reset_editor()
            report_permissions.clear()
            finalize_permissions.clear()
            detail.configure(text="")
            for item in data["items"]:
                report_permissions[item["id"]]=item["editar"]
                finalize_permissions[item["id"]]=item.get("validar",False)
                reports.insert("","end",iid=str(item["id"]),values=(item["titulo"],f"{item['inicio']}/{item['fin']}",item["estado"],"Edición" if item["editar"] else "Lectura"))
            next_reports=data["next"]
        def load_selected():
            nonlocal current_student
            selection=students.selection()
            if not selection or busy:
                return
            current_student=int(selection[0])
            reset_editor()
            clear(reports)
            detail.configure(text="")
            run(lambda:client.list_reports(current_student),show_reports)
        def show_context(data):
            context=data.get("contexto")
            panel=ttk.Frame(editor)
            panel.pack(fill="x",pady=4)
            if context is None:
                ttk.Label(panel,text="Identificación histórica no registrada; no se sustituye por datos actuales.",wraplength=460).pack(anchor="w")
                return
            name=f"{context['nombre']} {context['apellidos']} · CIAL: {context['cial'] or 'No registrado'}"
            academic=f"{context['curso_inicio']}/{context['curso_fin']} · {context['ensenanza']} · {context['nivel']} · Grupo {context['grupo']}"
            ttk.Label(panel,text=name,wraplength=460).pack(anchor="w")
            ttk.Label(panel,text=academic,wraplength=460).pack(anchor="w")
            author=context.get("profesional_nombre") or context["autor"]
            position=context.get("profesional_cargo") or "Cargo no registrado"
            centre=context.get("centro") or "No configurado"
            code=context.get("centro_codigo") or "Sin código"
            ttk.Label(panel,text=f"Autor: {author} · {position}",wraplength=460).pack(anchor="w")
            ttk.Label(panel,text=f"Centro: {centre} · {code}",wraplength=460).pack(anchor="w")
            ttk.Label(panel,text="Datos conservados en el momento de creación",font=("Segoe UI",9)).pack(anchor="w")
        def read_selected():
            selection=reports.selection()
            if not selection or busy:
                return
            reset_editor()
            detail.configure(text="")
            def show(data):
                nonlocal loaded
                value=data["contenido"]
                show_context(data)
                if data["titulo"] in BY_TITLE:
                    show_structured(data)
                    return
                # Solo presentar las opciones sintéticas de esta versión.
                demo=value.get("demo","Sin contenido DEMO") if isinstance(value,dict) else "Sin contenido DEMO"
                detail.configure(text=f"{data['titulo']} · Revisión {data['revision']} · {demo}")
                if report_permissions.get(data["id"]) and data["estado"]=="borrador":
                    loaded=(data["id"],data["revision"])
                    draft.set(demo if demo in ("A","B","C") else "A")
                    ttk.Label(editor,text="Contenido sintético:").pack(side="left")
                    for value in ("A","B","C"):
                        ttk.Radiobutton(editor,text=value,value=value,variable=draft).pack(side="left")
                    ttk.Button(editor,text="Guardar revisión",command=save).pack(side="right")
                    if finalize_permissions.get(data["id"]) and demo in ("A","B","C"):
                        ttk.Button(editor,text="Validar y cerrar",command=lambda:finalize(data)).pack(side="right")

            run(lambda:client.read_report(int(selection[0])),show)
        def show_structured(data):
            code=BY_TITLE[data["titulo"]]
            payload=data["contenido"] or empty_payload(code)
            validate_payload(data["titulo"],payload)
            rid,rev=data["id"],data["revision"]
            editable=bool(report_permissions.get(rid)) and data["estado"]=="borrador"
            detail.configure(text=f"{TEMPLATES[code][0]} · Revisión {rev} · Modelo interno DEMO")
            previous=(data.get("contexto") or {}).get("informe_previo")
            if code in PREVIOUS_REQUIRED:
                if not previous:
                    ttk.Label(editor,text="No consta informe previo; revise el expediente.").pack(anchor="w")
                    return
                ttk.Label(editor,text=f"Origen: informe {previous['id']} · Revisión {previous['revision']}",wraplength=460).pack(anchor="w")
            if code in AUX_TEMPLATES:
                ttk.Label(editor,text="Guía auxiliar NO OFICIAL · Solo datos ficticios").pack(anchor="w")
            variables={}
            panel=ttk.Frame(editor)
            panel.pack(fill="x")
            canvas=tk.Canvas(panel,height=150,highlightthickness=0)
            scroll=ttk.Scrollbar(panel,orient="vertical",command=canvas.yview)
            canvas.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right",fill="y")
            canvas.pack(side="left",fill="both",expand=True)
            fields_panel=ttk.Frame(canvas)
            region=canvas.create_window((0,0),window=fields_panel,anchor="nw")
            fields_panel.bind("<Configure>",lambda _:canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.bind("<Configure>",lambda event:canvas.itemconfigure(region,width=event.width))
            for field in TEMPLATES[code][1]:
                row=ttk.Frame(fields_panel)
                row.pack(fill="x",pady=2)
                ttk.Label(row,text=field,wraplength=230).pack(side="left",fill="x",expand=True)
                var=tk.StringVar(win,value=payload["campos"][field])
                variables[field]=var
                ttk.Combobox(row,textvariable=var,values=field_values(code,field),state="readonly" if editable else "disabled",width=22).pack(side="right")
            if editable:
                def store():
                    if busy:
                        return
                    content={"modelo":code,"version":1,"campos":{k:v.get() for k,v in variables.items()}}
                    def saved(result):
                        reset_editor()
                        detail.configure(text=f"Formulario guardado · Revisión {result['revision']}")
                    run(lambda:client.save_report(rid,rev,content),saved,conflict)
                ttk.Button(editor,text="Guardar formulario",command=store).pack(anchor="e",pady=4)
                if finalize_permissions.get(rid):
                    def close_structured():
                        if busy:
                            return
                        content={"modelo":code,"version":1,"campos":{k:v.get() for k,v in variables.items()}}
                        try:
                            validate_payload(data["titulo"],content,complete=True)
                        except ValueError:
                            messagebox.showwarning("Orienta360","Complete todos los apartados antes de validar.",parent=win)
                            return
                        if content!=data["contenido"]:
                            messagebox.showwarning("Orienta360","Guarde y vuelva a abrir el formulario antes de validar.",parent=win)
                            return
                        close_saved(rid,rev)
                    ttk.Button(editor,text="Validar y cerrar",command=close_structured).pack(anchor="e",pady=4)
        def finalize(data):
            if busy or loaded!=(data["id"],data["revision"]):
                return
            if draft.get()!=data["contenido"].get("demo"):
                messagebox.showwarning("Orienta360","Guarde los cambios antes de validar.",parent=win)
                return
            close_saved(*loaded)
        def close_saved(rid,rev):
            if busy:
                return
            if not messagebox.askyesno("Validación interna","Cerrar definitivamente esta revisión guardada? No podrá editarse ni recuperar versiones sobre este informe. No equivale a firma electrónica.",parent=win):
                return
            def completed(result):
                reset_editor()
                report_permissions[rid]=False
                finalize_permissions[rid]=False
                if reports.exists(str(rid)):
                    reports.set(str(rid),"state","revisado")
                    reports.set(str(rid),"access","Lectura")
                detail.configure(text=f"Informe revisado · Revisión {result['revision']} · Solo lectura")
            run(lambda:client.finalize_report(rid,rev),completed,conflict)
        def conflict():
            reset_editor()
            detail.configure(text="Informe modificado o no editable. Consulte de nuevo antes de guardar.")
            messagebox.showwarning("Orienta360","No se guardaron los cambios. Recargue el informe.",parent=win)
        def save():
            if busy or loaded is None:
                return
            rid,revision=loaded
            value=draft.get()
            def saved(result):
                reset_editor()
                detail.configure(text=f"Guardado correctamente · Revisión {result['revision']}")
            run(lambda:client.save_report(rid,revision,{"demo":value}),saved,conflict)
        def create():
            if busy or current_student is None or not student_permissions.get(current_student):
                return
            if students.selection()!=(str(current_student),):
                messagebox.showwarning("Orienta360","Abra primero el expediente seleccionado.",parent=win)
                return
            from tkinter import simpledialog
            options={**TITLES,"seguimiento":"Seguimiento básico","orientacion":"Orientación básica","entrevista":"Entrevista básica"}
            class ModelDialog(simpledialog.Dialog):
                def body(self,master):
                    ttk.Label(master,text="Seleccione un modelo de demostración").pack(anchor="w",pady=6)
                    self.choice=ttk.Combobox(master,state="readonly",width=70,values=[f"{k} · {v}" for k,v in options.items()])
                    self.choice.pack(fill="x",pady=6)
                    self.choice.current(0)
                    return self.choice
                def apply(self):
                    self.result=list(options)[self.choice.current()]
            kind=ModelDialog(win,title="Nuevo informe DEMO").result
            if kind not in options:
                return
            if not messagebox.askyesno("Confirmar","Crear un informe ficticio en el expediente abierto?",parent=win):
                return
            sid=current_student
            previous=None
            if kind in PREVIOUS_REQUIRED:
                chosen=reports.selection()
                if not chosen:
                    messagebox.showwarning("Orienta360","Seleccione primero el informe psicopedagógico revisado de origen en el expediente.",parent=win)
                    return
                previous=int(chosen[0])
                if reports.set(chosen[0],"state")!="revisado" or reports.set(chosen[0],"title") not in {TITLES[k] for k in PREVIOUS_TYPES}:
                    messagebox.showwarning("Orienta360","El informe seleccionado no es un origen compatible.",parent=win)
                    return
                if not messagebox.askyesno("Informe previo",f"Vincular al informe revisado {previous}?",parent=win):
                    return
            def created(result):
                reset_editor()
                status.set("Informe creado. Actualice el expediente para consultarlo.")
            run(lambda:client.create_report(sid,kind,previous),created,lambda:messagebox.showwarning("Orienta360","Compruebe matrícula, etapa y, cuando proceda, el informe previo revisado.",parent=win))
        def history():
            selection=reports.selection()
            if busy or not selection:
                return
            rid=int(selection[0])
            reset_editor()
            detail.configure(text="")
            def fetch():
                current=client.read_report(rid)
                return current,client.report_history(rid)
            def display(result):
                current,page=result
                show_history(current,page)
            def show_history(current,page):
                reset_editor()
                show_context(current)
                detail.configure(text=f"Historial · {current['titulo']} · Revisión actual {current['revision']}")
                revisions=ttk.Treeview(editor,columns=("revision","fecha","editor","origen"),show="headings",height=4,selectmode="browse")
                for col,label,width in (("revision","Rev.",45),("fecha","Fecha",150),("editor","Profesional",110),("origen","Origen",80)):
                    revisions.heading(col,text=label)
                    revisions.column(col,width=width)
                revisions.pack(fill="x")
                items={item["revision"]:item for item in page["items"]}
                for number,item in items.items():
                    revisions.insert("","end",iid=str(number),values=(number,item["fecha"][:19],item["editor"] or "No registrado",item["origen"]))
                comparison=ttk.Label(editor,text="Seleccione una revisión para compararla con la actual.",wraplength=460)
                comparison.pack(fill="x")
                def describe(data):
                    if data=={}:
                        return "Sin contenido"
                    if isinstance(data,dict) and isinstance(data.get("campos"),dict):
                        return f"{sum(bool(v) for v in data["campos"].values())}/{len(data["campos"])} apartados cumplimentados"
                    return str(data.get("demo","No disponible")) if isinstance(data,dict) else "No disponible"
                def compare(_=None):
                    sel=revisions.selection()
                    if not sel:
                        return
                    item=items[int(sel[0])]
                    old,new=describe(item["contenido"]),describe(current["contenido"])
                    comparison.configure(text=f"Revisión {item['revision']}: {old} | Actual {current['revision']}: {new} · "+("Iguales" if item["contenido"]==current["contenido"] else "Diferentes"))
                revisions.bind("<<TreeviewSelect>>",compare)
                actions=ttk.Frame(editor)
                actions.pack(fill="x")
                def recover():
                    sel=revisions.selection()
                    if busy or not sel:
                        return
                    source=int(sel[0])
                    expected=current["revision"]
                    if source>=expected:
                        return
                    if not messagebox.askyesno("Recuperar versión",f"Copiar contenido de revisión {source} como una nueva revisión? Se conservará todo el historial.",parent=win):
                        return
                    def recovered(result):
                        reset_editor()
                        detail.configure(text=f"Recuperada revisión {result['origen']} como revisión {result['revision']}.")
                    run(lambda:client.restore_revision(rid,source,expected),recovered,conflict)
                if report_permissions.get(rid) and current["estado"]=="borrador":
                    ttk.Button(actions,text="Recuperar seleccionada",command=recover).pack(side="left")
                if page["next"] is not None:
                    def next_page():
                        if not busy:
                            run(lambda:client.report_history(rid,page["next"]),lambda data:show_history(current,data))
                    ttk.Button(actions,text="Más revisiones",command=next_page).pack(side="right")
            run(fetch,display)
        def preview_selected():
            selection=reports.selection()
            if busy or not selection:
                return
            rid=int(selection[0])
            if reports.set(selection[0],"state")!="revisado":
                messagebox.showwarning("Orienta360","La exportación requiere un informe revisado.",parent=win)
                return
            def display(data):
                reset_editor()
                try:
                    document=document_preview(data)
                except (ValueError,KeyError):
                    detail.configure(text="No se puede exportar: falta identificación histórica o el contenido es incompatible.")
                    return
                detail.configure(text=f"Vista previa textual · Informe {rid} · Revisión {data['revision']}")
                panel=ttk.Frame(editor)
                panel.pack(fill="x")
                view=tk.Text(panel,height=9,wrap="word")
                scrollbar=ttk.Scrollbar(panel,command=view.yview)
                view.configure(yscrollcommand=scrollbar.set)
                scrollbar.pack(side="right",fill="y")
                view.pack(side="left",fill="both",expand=True)
                view.insert("1.0",document)
                view.configure(state="disabled")
                actions=ttk.Frame(editor)
                actions.pack(fill="x",pady=4)
                def save_document(fmt):
                    if busy:
                        return
                    if not messagebox.askyesno("Exportación local","Se guardará un documento DEMO sin cifrar. Elija una carpeta local autorizada, no compartida ni sincronizada. Continuar?",parent=win):
                        return
                    destination=filedialog.asksaveasfilename(parent=win,defaultextension="."+fmt,
                        filetypes=[(fmt.upper(),"*."+fmt)],initialfile=f"Orienta360-DEMO-{rid}-R{data['revision']}.{fmt}",confirmoverwrite=False)
                    if not destination:
                        return
                    if not messagebox.askyesno("Confirmar exportación","Exportar exactamente esta revisión? No se sobrescriben archivos existentes.",parent=win):
                        return
                    def generate():
                        report=client.authorize_export(rid,data["revision"],fmt)
                        try:
                            export_file(report,fmt,destination)
                            return True
                        except (OSError,ValueError):
                            return False
                    def finished(ok):
                        if ok:
                            messagebox.showinfo("Orienta360","Documento guardado. Custodie la copia local.",parent=win)
                        else:
                            messagebox.showerror("Orienta360","No se pudo guardar. Revise la ruta y use un nombre nuevo.",parent=win)
                    run(generate,finished,conflict)
                def print_document():
                    if busy:
                        return
                    try:
                        printers=local_printers()
                    except Exception:
                        printers=()
                    if not printers:
                        messagebox.showwarning("Orienta360","No hay impresoras locales admitidas.",parent=win)
                        return
                    from tkinter import simpledialog
                    class PrinterDialog(simpledialog.Dialog):
                        def body(self,master):
                            ttk.Label(master,text="Seleccione explícitamente una impresora local.").pack(anchor="w",pady=6)
                            self.choice=ttk.Combobox(master,state="readonly",values=printers,width=65)
                            self.choice.pack(fill="x")
                            return self.choice
                        def validate(self):
                            return self.choice.get() in printers
                        def apply(self):
                            self.result=self.choice.get()
                    printer=PrinterDialog(win,title="Impresión DEMO").result
                    if not printer:
                        return
                    if not messagebox.askyesno("Confirmar impresión",
                        "Se enviarán todas las páginas de esta revisión a "+printer+
                        ". La cola de Windows y el dispositivo pueden conservar copias. Compruebe que la impresora está autorizada y bajo su control. Continuar?",parent=win):
                        return
                    def generate():
                        report=client.authorize_print(rid,data["revision"])
                        try:
                            return print_pdf(document_bytes(report,"pdf"),printer)
                        except Exception:
                            return None
                    def finished(result):
                        if result is None:
                            messagebox.showerror("Orienta360","No se confirmó el envío completo. Compruebe la cola antes de repetir.",parent=win)
                        else:
                            messagebox.showinfo("Orienta360",f"Enviadas {result['paginas']} páginas a la cola. Compruebe la salida física.",parent=win)
                    run(generate,finished,conflict)
                def graphic():
                    if busy:
                        return
                    def generate():
                        report=client.read_report(rid)
                        if report["revision"]!=data["revision"]:
                            raise RevisionConflict()
                        return document_bytes(report,"pdf")
                    def show_pdf(pdf):
                        panel.pack_forget()
                        actions.pack_forget()
                        try:
                            viewer=mount_viewer(editor,pdf,activity)
                        except Exception:
                            panel.pack(fill="x")
                            actions.pack(fill="x",pady=4)
                            messagebox.showerror("Orienta360","No se pudo representar el PDF.",parent=win)
                            return
                        detail.configure(text=f"Vista PDF · Informe {rid} · Revisión {data['revision']}")
                        def back():
                            viewer.destroy()
                            panel.pack(fill="x")
                            actions.pack(fill="x",pady=4)
                            detail.configure(text=f"Vista previa textual · Informe {rid} · Revisión {data['revision']}")
                        def print_from_view():
                            if not busy:
                                back()
                                print_document()
                        ttk.Button(viewer,text="Imprimir",command=print_from_view).pack(anchor="e",pady=3)
                        ttk.Button(viewer,text="Volver a la vista textual",command=back).pack(anchor="e",pady=3)
                    run(generate,show_pdf,conflict)
                ttk.Button(actions,text="Ver PDF",command=graphic).pack(side="left",padx=3)
                ttk.Button(actions,text="Imprimir",command=print_document).pack(side="left",padx=3)
                for fmt in FORMATS:
                    ttk.Button(actions,text=fmt.upper(),command=lambda f=fmt:save_document(f)).pack(side="left",padx=3)
            run(lambda:client.read_report(rid),display)
        def page_students():
            if next_students is not None:
                run(lambda:client.list_expedients(next_students),show_students)
        def page_reports():
            if current_student is not None and next_reports is not None:
                run(lambda:client.list_reports(current_student,next_reports),show_reports)
        for frame,label,action in ((bar,"Actualizar",lambda:run(client.list_expedients,show_students)),
            (bar,"Cerrar sesión",lambda:lock("Sesión cerrada.")),(left,"Abrir expediente",load_selected),
            (left,"Página siguiente",page_students),(right,"Nuevo informe",create),(right,"Consultar informe",read_selected),(right,"Historial de versiones",history),(right,"Previsualizar y exportar",preview_selected),(right,"Página siguiente",page_reports)):
            b=ttk.Button(frame,text=label,command=action)
            b.pack(side="left",padx=3) if frame==bar else b.pack(fill="x",pady=2)
            controls.append(b)
        show_students(initial)
    def tick():
        if signed and not busy and time.monotonic()-last>=240:
            lock("Sesión bloqueada por inactividad.")
        win.after(1000,tick)
    def close():
        if busy:
            return
        wipe()
        run(lambda:client.logout(),lambda _:win.destroy()) if client.token else win.destroy()
    win.bind("<ButtonPress>",activity)
    win.bind("<KeyPress>",activity)
    win.protocol("WM_DELETE_WINDOW",close)
    login_screen()
    tick()

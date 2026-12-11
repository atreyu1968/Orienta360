"""Interfaz del laboratorio genérico. Se abre desde el lanzador sin abrir el almacén."""
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox
from biblioteca_redaccion import TOPICS,VARIANTS
from laboratorio_plantillas import COUNTS,request,validate,save_reviewed,approved,fill_approved

def resource_root():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()/".local"/"share")/"Orienta360"/"plantillas-genericas"

def open_lab(parent):
    win=tk.Toplevel(parent)
    win.title("Laboratorio de plantillas genéricas")
    win.transient(parent)
    win.geometry(f"{min(850,win.winfo_screenwidth()-60)}x{min(700,win.winfo_screenheight()-100)}")
    win.grab_set()
    def close():
        win.destroy()
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="SOLO RECURSOS GENÉRICOS · No copie datos de expedientes ni del centro. No hay conexión directa a IA.",wraplength=790).pack(anchor="w",pady=4)
    topics={t.category+" | "+t.subject:t.id for t in TOPICS}
    selected=tk.StringVar(value=next(iter(topics)))
    style=tk.StringVar(value=VARIANTS[0])
    count=tk.StringVar(value=str(COUNTS[0]))
    ttk.Combobox(frame,textvariable=selected,values=list(topics),state="readonly").pack(fill="x",pady=2)
    row=ttk.Frame(frame)
    row.pack(fill="x")
    ttk.Combobox(row,textvariable=style,values=VARIANTS,state="readonly").pack(side="left",fill="x",expand=True,padx=(0,5))
    ttk.Combobox(row,textvariable=count,values=[str(c) for c in COUNTS],state="readonly",width=5).pack(side="left")
    ttk.Label(frame,text="1. Petición pública generada (sin datos personales)").pack(anchor="w",pady=(5,0))
    prompt=tk.Text(frame,height=7,wrap="word",state="disabled")
    prompt.pack(fill="both",expand=True)
    ttk.Label(frame,text="2. Pegue únicamente el JSON genérico devuelto por la IA autorizada.").pack(anchor="w",pady=(5,0))
    response=tk.Text(frame,height=7,wrap="word")
    response.pack(fill="both",expand=True)
    state={"raw":None,"args":None}
    def args():return (topics[selected.get()],style.get(),int(count.get()))
    def invalidate(*_):
        state.update(raw=None,args=None)
        save.configure(state="disabled")
    def show_prompt(*_):
        invalidate()
        prompt.configure(state="normal");prompt.delete("1.0","end");prompt.insert("1.0",request(*args()));prompt.configure(state="disabled")
    def copy():
        # No se copia el cuadro de respuesta ni ningún dato del usuario.
        win.clipboard_clear()
        win.clipboard_append(request(*args()))
        messagebox.showinfo("Petición genérica","Copie únicamente esta petición en un servicio autorizado. No adjunte documentos ni añada información del alumnado.",parent=win)
    def inspect():
        try:
            raw=response.get("1.0","end-1c")
            data=validate(raw,*args())
            state.update(raw=raw,args=args())
            messagebox.showinfo("Validación de estructura","\n\n".join(data["templates"])+"\n\nCompruebe que son recursos neutros, sin hechos, datos personales ni decisiones. La comprobación de sintaxis no garantiza anonimato.",parent=win)
            save.configure(state="normal")
        except (ValueError,UnicodeError) as exc:
            invalidate()
            messagebox.showerror("Plantillas",str(exc),parent=win)
    def keep():
        if state["raw"]!=response.get("1.0","end-1c") or state["args"]!=args():
            invalidate()
            return
        if not messagebox.askyesno("Revisión profesional","Confirme que ha revisado todas las variantes y que contienen exclusivamente texto genérico, sin datos personales ni conclusiones. Se guardarán sin cifrar como recursos locales.",parent=win):return
        try:
            save_reviewed(resource_root(),state["raw"],*state["args"],confirmed=True)
            invalidate()
            response.delete("1.0","end")
            messagebox.showinfo("Biblioteca","Paquete genérico guardado. Disponible en Biblioteca de expresiones → Recursos revisados.",parent=win)
        except (OSError,ValueError,UnicodeError) as exc:messagebox.showerror("Plantillas",str(exc),parent=win)
    buttons=ttk.Frame(frame)
    buttons.pack(fill="x",pady=5)
    ttk.Button(buttons,text="Copiar petición pública",command=copy).pack(side="left")
    ttk.Button(buttons,text="Comprobar JSON",command=inspect).pack(side="left",padx=4)
    save=ttk.Button(buttons,text="Guardar recurso revisado",command=keep,state="disabled")
    save.pack(side="left")
    ttk.Button(buttons,text="Cerrar",command=close).pack(side="right")
    for v in (selected,style,count):v.trace_add("write",show_prompt)
    response.bind("<KeyRelease>",invalidate)
    show_prompt()

def open_reviewed(parent,field,insert):
    """No comparte contenido con el laboratorio; rellena el recurso solo en memoria."""
    items=approved(resource_root(),field)
    if not items:
        messagebox.showinfo("Recursos revisados","No hay paquetes compatibles. Créelos desde el laboratorio del lanzador, sin abrir expedientes.",parent=parent)
        return
    win=tk.Toplevel(parent)
    win.title("Recursos genéricos revisados · Local")
    win.geometry("760x570")
    win.transient(parent)
    win.grab_set()
    def close():
        win.destroy()
        if parent.winfo_exists():parent.grab_set()
    win.protocol("WM_DELETE_WINDOW",close)
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Seleccione una estructura previamente revisada. Introduzca solo datos ficticios. El contenido no se envía al laboratorio.",wraplength=700).pack(anchor="w")
    lb=tk.Listbox(frame,height=7,exportselection=False)
    lb.pack(fill="x",pady=5)
    for _,i,subject,style,template in items:lb.insert("end",subject+" | "+style+" | "+template.split(":")[0])
    generic=tk.StringVar(value="Seleccione una estructura.")
    ttk.Label(frame,textvariable=generic,wraplength=700).pack(anchor="w")
    ttk.Label(frame,text="Observación constatada").pack(anchor="w")
    note=tk.Text(frame,height=4,wrap="word")
    note.pack(fill="x",pady=3)
    ttk.Label(frame,text="Vista previa").pack(anchor="w")
    preview=tk.Text(frame,height=5,wrap="word",state="disabled")
    preview.pack(fill="both",expand=True)
    state={"result":None}
    def current():
        sel=lb.curselection()
        if not sel:raise ValueError("Seleccione un recurso.")
        filename,i,*_=items[sel[0]]
        return (filename,i,note.get("1.0","end-1c"))
    def show(text):
        preview.configure(state="normal");preview.delete("1.0","end");preview.insert("1.0",text);preview.configure(state="disabled")
    def invalidate(*_):
        state["result"]=None
        accept.configure(state="disabled")
        show("")
    def choose(*_):
        sel=lb.curselection()
        generic.set(items[sel[0]][4] if sel else "Seleccione una estructura.")
        invalidate()
    def generate():
        try:
            args=current()
            text=fill_approved(resource_root(),field,*args)
            state["result"]=(args,text)
            show(text)
            accept.configure(state="normal")
        except ValueError as exc:
            invalidate()
            messagebox.showerror("Recurso",str(exc),parent=win)
    def use():
        try:
            args=current()
            if state["result"]!=(args,fill_approved(resource_root(),field,*args)):raise ValueError("Genere de nuevo la vista previa.")
            if messagebox.askyesno("Insertar","¿Añadir este fragmento a las notas locales? Revise su sentido y procedencia.",parent=win):
                filename,index,note=args
                text=state["result"][1]
                insert(text,{"tipo":"recurso","paquete":filename,"indice":index,"nota":note,"texto":text})
                close()
        except ValueError as exc:messagebox.showerror("Recurso",str(exc),parent=win)
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=4)
    ttk.Button(bar,text="Previsualizar recurso",command=generate).pack(side="left")
    accept=ttk.Button(bar,text="Añadir a notas",command=use,state="disabled")
    accept.pack(side="left",padx=5)
    ttk.Button(bar,text="Cancelar",command=close).pack(side="right")
    lb.bind("<<ListboxSelect>>",choose)
    note.bind("<KeyRelease>",invalidate)

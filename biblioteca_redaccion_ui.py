"""Selector de estructuras genéricas. Los valores se rellenan exclusivamente en local."""
import tkinter as tk
from tkinter import ttk,messagebox
from biblioteca_redaccion import topics,fill,VARIANTS,VERSION
from laboratorio_ui import open_reviewed

def open_library(parent,field,insert):
    win=tk.Toplevel(parent)
    win.title("Biblioteca profesional · Sin conexión")
    win.transient(parent)
    win.geometry("740x590")
    win.minsize(580,460)
    win.grab_set()
    def close():
        win.destroy()
        if parent.winfo_exists(): parent.grab_set()
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text=field+" · Biblioteca "+VERSION,wraplength=690,font=("Segoe UI",11,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Seleccione un tema y aporte la información constatada. El fragmento no presupone ningún hecho ni propone una decisión.",wraplength=690).pack(anchor="w",pady=4)
    query=tk.StringVar()
    ttk.Entry(frame,textvariable=query).pack(fill="x",pady=3)
    results=tk.Listbox(frame,height=6,exportselection=False)
    results.pack(fill="x",pady=3)
    hint=tk.StringVar(value="Seleccione un tema.")
    ttk.Label(frame,textvariable=hint,wraplength=690).pack(anchor="w",pady=3)
    variant=tk.StringVar(value=VARIANTS[0])
    ttk.Combobox(frame,textvariable=variant,values=VARIANTS,state="readonly").pack(fill="x",pady=4)
    ttk.Label(frame,text="Información constatada / propuesta del profesional (solo datos ficticios)").pack(anchor="w")
    value=tk.Text(frame,height=4,wrap="word")
    value.pack(fill="x",pady=3)
    ttk.Label(frame,text="Fragmento resultante").pack(anchor="w")
    preview=tk.Text(frame,height=5,wrap="word",state="disabled")
    preview.pack(fill="both",expand=True)
    state={"items":[],"result":None}
    def show(text):
        preview.configure(state="normal");preview.delete("1.0","end");preview.insert("1.0",text);preview.configure(state="disabled")
    def invalidate(*_):
        state["result"]=None
        accept.configure(state="disabled")
        show("")
    def choose(*_):
        sel=results.curselection()
        hint.set(state["items"][sel[0]].instruction if sel else "Seleccione un tema.")
        invalidate()
    def refresh(*_):
        state["items"]=topics(field,query.get())
        results.delete(0,"end")
        for t in state["items"]: results.insert("end",t.subject.capitalize())
        choose()
    def inputs():
        sel=results.curselection()
        if not sel: raise ValueError("Seleccione un tema de redacción.")
        return (state["items"][sel[0]].id,variant.get(),value.get("1.0","end-1c"))
    def generate():
        try:
            args=inputs()
            text=fill(field,*args)
            state["result"]=(args,text)
            show(text)
            accept.configure(state="normal")
        except ValueError as exc:
            invalidate()
            messagebox.showerror("Biblioteca",str(exc),parent=win)
    def use():
        try:
            if state["result"] is None or state["result"][0]!=inputs():
                invalidate()
                raise ValueError("Genere de nuevo la vista previa.")
            if messagebox.askyesno("Añadir fragmento","¿Añadir esta redacción a las notas del apartado? Compruebe que refleja información constatada.",parent=win):
                topic,variant,note=state["result"][0]
                text=state["result"][1]
                insert(text,{"tipo":"biblioteca","tema":topic,"estilo":variant,"nota":note,"texto":text})
                close()
        except ValueError as exc:
            messagebox.showerror("Biblioteca",str(exc),parent=win)
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=5)
    ttk.Button(bar,text="Previsualizar fragmento",command=generate).pack(side="left")
    accept=ttk.Button(bar,text="Añadir a notas",command=use,state="disabled")
    accept.pack(side="left",padx=5)
    ttk.Button(bar,text="Recursos revisados",command=lambda:open_reviewed(win,field,insert)).pack(side="left",padx=4)
    ttk.Button(bar,text="Cancelar",command=close).pack(side="right")
    query.trace_add("write",refresh)
    variant.trace_add("write",invalidate)
    results.bind("<<ListboxSelect>>",choose)
    value.bind("<KeyRelease>",invalidate)
    refresh()

"""Asistente de redacción local. Sin portapapeles, conexiones ni archivos temporales."""
import tkinter as tk
from tkinter import ttk,messagebox
from redaccion_local import STYLES,eligible,permitted,evidence,draft,compose,fingerprint
from biblioteca_redaccion_ui import open_library

def open_assistant(parent,widgets,apply,db=None,aid=None,report=None):
    """apply(field, text, provenance) solo modifica el borrador abierto."""
    allowed=[k for k in widgets if eligible(report["codigo"],k)] if report is not None else [k for k in widgets if permitted(k)]
    if not allowed:
        messagebox.showinfo("Redacción local","Este modelo se cumplimenta manualmente.",parent=parent)
        return
    win=tk.Toplevel(parent)
    win.title("Redacción local · Sin conexión")
    win.transient(parent)
    win.geometry("760x650")
    win.grab_set()
    def close():
        win.destroy()
        if parent.winfo_exists(): parent.grab_set()
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Organice notas y evidencias constatadas. No se generan hechos ni decisiones.",wraplength=700).pack(anchor="w")
    field=tk.StringVar(value=allowed[0])
    ttk.Combobox(frame,textvariable=field,values=allowed,state="readonly").pack(fill="x",pady=4)
    style=tk.StringVar(value=STYLES[0])
    ttk.Combobox(frame,textvariable=style,values=STYLES,state="readonly").pack(fill="x",pady=4)
    note_bar=ttk.Frame(frame)
    note_bar.pack(fill="x")
    ttk.Label(note_bar,text="Notas aportadas por el profesional (datos ficticios)").pack(side="left")
    ttk.Button(note_bar,text="Biblioteca de expresiones",command=lambda:open_library(win,field.get(),append_fragment)).pack(side="right")
    notes=tk.Text(frame,height=4,wrap="word")
    notes.pack(fill="x",pady=3)
    ttk.Label(frame,text="Evidencias disponibles · seleccione únicamente las pertinentes (máximo 8)").pack(anchor="w")
    lb=tk.Listbox(frame,height=5,selectmode="multiple",exportselection=False)
    lb.pack(fill="x",pady=3)
    ttk.Label(frame,text="Contenido de la evidencia seleccionada").pack(anchor="w")
    source=tk.Text(frame,height=3,wrap="word",state="disabled")
    source.pack(fill="x")
    ttk.Label(frame,text="Vista previa del borrador").pack(anchor="w",pady=(5,0))
    preview=tk.Text(frame,height=6,wrap="word",state="disabled")
    preview.pack(fill="both",expand=True)
    state={"items":[],"result":None,"refs":[]}
    def show(w,text):
        w.configure(state="normal");w.delete("1.0","end");w.insert("1.0",text);w.configure(state="disabled")
    def invalidate(*_):
        state["result"]=None
        accept.configure(state="disabled")
        show(preview,"")
    def current_notes(): return notes.get("1.0","end-1c")
    def append_fragment(text,ref):
        previous=current_notes()
        separator="\n\n" if previous.strip() else ""
        if len(previous+separator+text)> (4000 if report is not None else 5000):
            raise ValueError("El apartado excede el límite. Reduzca las notas antes de añadir otro fragmento.")
        if len(state["refs"])>=32:raise ValueError("Máximo de referencias por apartado alcanzado.")
        notes.insert("end-1c",separator+text)
        state["refs"].append(ref)
        invalidate()
    def selection(*_):
        show(source,"\n\n".join(state["items"][i].text for i in lb.curselection()))
        invalidate()
    def refresh(*_):
        # Cargar datos existentes, sin sustituir el apartado hasta aceptar.
        state["refs"]=[]
        notes.delete("1.0","end")
        notes.insert("1.0",widgets[field.get()].get("1.0","end-1c"))
        lb.delete(0,"end")
        state["items"]=evidence(db,aid,report["curso_id"],report["fecha"],report["codigo"],field.get()) if report is not None else []
        for e in state["items"]: lb.insert("end",e.label+" · "+e.token)
        show(source,"")
        invalidate()
    def generate():
        try:
            tokens=[state["items"][i].token for i in lb.curselection()]
            key=field.get()
            n=current_notes()
            if report is None:
                text=compose(key,style.get(),n,limit=5000)
                spec={"notas":n,"plantillas_pendientes":list(state["refs"]),"sha256_texto":fingerprint(text),"estilo":style.get()}
            else:
                text,meta=draft(db,aid,report,key,style.get(),n,tokens)
                spec={**meta,"notas":n,"tokens":tokens,"plantillas_pendientes":list(state["refs"])}
            state["result"]=(key,text,spec,n,style.get(),tuple(tokens))
            show(preview,text)
            accept.configure(state="normal")
        except Exception as exc:
            invalidate()
            messagebox.showerror("Redacción local",str(exc),parent=win)
    def use():
        result=state["result"]
        if result is None:return
        key,text,spec,n,mode,tokens=result
        if key!=field.get() or n!=current_notes() or mode!=style.get() or tokens!=tuple(state["items"][i].token for i in lb.curselection()):
            invalidate()
            messagebox.showinfo("Redacción local","Genere de nuevo la vista previa.",parent=win)
            return
        if messagebox.askyesno("Insertar borrador","¿Sustituir el contenido del apartado seleccionado? Revise las evidencias antes de marcar el informe como revisado.",parent=win):
            apply(key,text,spec)
            close()
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=(6,0))
    ttk.Button(bar,text="Generar borrador local",command=generate).pack(side="left")
    accept=ttk.Button(bar,text="Insertar en apartado",command=use,state="disabled")
    accept.pack(side="left",padx=5)
    ttk.Button(bar,text="Cancelar",command=close).pack(side="right")
    field.trace_add("write",refresh)
    style.trace_add("write",invalidate)
    lb.bind("<<ListboxSelect>>",selection)
    notes.bind("<KeyRelease>",invalidate)
    refresh()

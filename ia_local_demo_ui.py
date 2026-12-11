"""Banco experimental sin expediente abierto. Nunca acepta texto libre."""
import queue
import threading
import tkinter as tk
from tkinter import ttk,messagebox
from ia_local_demo import SAMPLES,OPERATIONS,installed,generate

def open_demo(parent):
    win=tk.Toplevel(parent)
    win.title("IA local experimental · Solo casos sintéticos")
    win.transient(parent)
    win.geometry(f"{min(850,win.winfo_screenwidth()-60)}x{min(700,win.winfo_screenheight()-100)}")
    win.grab_set()
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Banco de pruebas de Ollama. No abre expedientes, no instala modelos y no guarda resultados. Requiere servicio local autorizado, nube desactivada y salida a Internet bloqueada por TIC.",wraplength=790).pack(anchor="w",pady=4)
    topics={v[0]:k for k,v in SAMPLES.items()}
    sample=tk.StringVar(value=next(iter(topics)))
    op=tk.StringVar(value="reformular")
    model=tk.StringVar()
    available={}
    ready=tk.BooleanVar(value=False)
    status=tk.StringVar(value="Sin conexión al servicio. Compruebe los requisitos antes de empezar.")
    ttk.Checkbutton(frame,text="Confirmo que es una prueba sintética y que TIC ha aislado el servicio local.",variable=ready).pack(anchor="w")
    ttk.Label(frame,text="Modelo ya instalado").pack(anchor="w")
    row=ttk.Frame(frame);row.pack(fill="x")
    models=ttk.Combobox(row,textvariable=model,values=(),state="readonly")
    models.pack(side="left",fill="x",expand=True)
    ttk.Label(frame,text="Caso sintético predefinido").pack(anchor="w",pady=(5,0))
    cases=ttk.Combobox(frame,textvariable=sample,values=list(topics),state="readonly")
    cases.pack(fill="x")
    modes=ttk.Combobox(frame,textvariable=op,values=list(OPERATIONS),state="readonly")
    modes.pack(fill="x",pady=4)
    ttk.Label(frame,text="Texto original (solo lectura)").pack(anchor="w")
    original=tk.Text(frame,height=5,wrap="word",state="disabled")
    original.pack(fill="x",pady=3)
    ttk.Label(frame,text="Propuesta generada (no validada)").pack(anchor="w")
    output=tk.Text(frame,height=8,wrap="word",state="disabled")
    output.pack(fill="both",expand=True,pady=3)
    ttk.Label(frame,textvariable=status,wraplength=790).pack(anchor="w",pady=4)
    bar=ttk.Frame(frame);bar.pack(fill="x")
    q=queue.Queue()
    state={"busy":False,"poll":None}
    def show(widget,text):
        widget.configure(state="normal");widget.delete("1.0","end");widget.insert("1.0",text);widget.configure(state="disabled")
    def clear(*_):
        show(original,SAMPLES[topics[sample.get()]][1])
        show(output,"")
    def enabled(*_):
        discover.configure(state="normal" if ready.get() and not state["busy"] else "disabled")
        run.configure(state="normal" if ready.get() and not state["busy"] and model.get() in available else "disabled")
    def finish():
        state["poll"]=None
        try:kind,data=q.get_nowait()
        except queue.Empty:
            state["poll"]=win.after(120,finish)
            return
        state["busy"]=False
        if kind=="models":
            available.clear();available.update(data)
            models.configure(values=list(available))
            model.set(next(iter(available),""))
            status.set(f"{len(available)} modelos compatibles encontrados. No se descargó ninguno.")
        elif kind=="result":
            show(output,data["propuesta"])
            status.set(data["modelo"]+" · "+data["digest"][:12]+" · Compare hechos, cantidades, negaciones e incertidumbres.")
        else:status.set("Prueba no completada. Compruebe el servicio local y sus modelos.")
        for w in (models,cases,modes):w.configure(state="readonly")
        consent.configure(state="normal")
        enabled()
    def start(kind,work):
        if not ready.get() or state["busy"]:return
        state["busy"]=True
        show(output,"")
        status.set("Consultando servicio local..." if kind=="models" else "Generando propuesta sintética...")
        for w in (models,cases,modes,consent):w.configure(state="disabled")
        enabled()
        def worker():
            try:q.put((kind,work()))
            except Exception:q.put(("error",None))
        threading.Thread(target=worker,daemon=True).start()
        state["poll"]=win.after(120,finish)
    # La confirmación no verifica el aislamiento: la responsabilidad es de TIC.
    consent=next(w for w in frame.winfo_children() if isinstance(w,ttk.Checkbutton))
    discover=ttk.Button(row,text="Detectar modelos locales",command=lambda:start("models",installed))
    discover.pack(side="left",padx=4)
    def run_sample():
        key=topics[sample.get()];operation=op.get();name=model.get()
        if name not in available:return
        digest=available[name]
        start("result",lambda:generate(key,operation,name,digest,confirmed=True))
    run=ttk.Button(bar,text="Probar redacción",command=run_sample)
    run.pack(side="left")
    def close():
        if state["poll"] is not None:win.after_cancel(state["poll"])
        win.destroy()
    ttk.Button(bar,text="Cerrar",command=close).pack(side="right")
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    sample.trace_add("write",clear)
    op.trace_add("write",clear)
    model.trace_add("write",enabled)
    ready.trace_add("write",enabled)
    clear();enabled()

"""Asistente de varios apartados. Conserva todos los campos existentes."""
import tkinter as tk
from tkinter import ttk,messagebox
from redaccion_local import STYLES,evidence
from informe_guiado import allowed,status,build,validate_application
from biblioteca_redaccion_ui import open_library

def open_wizard(parent,read_values,widgets,insert,db=None,aid=None,report=None):
    original=read_values()
    editable=set(widgets)
    keys=list(original)
    if not any(not v.strip() and k in editable and allowed(k,report) for k,v in original.items()):
        messagebox.showinfo("Informe guiado","No hay apartados narrativos vacíos disponibles.",parent=parent)
        return
    win=tk.Toplevel(parent)
    win.title("Informe guiado · Sin conexión")
    win.geometry(f"{min(1050,win.winfo_screenwidth()-60)}x{min(700,win.winfo_screenheight()-100)}")
    win.transient(parent)
    win.grab_set()
    def close():
        win.destroy()
        if parent.winfo_exists(): parent.grab_set()
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Prepare apartados vacíos. Pulse Preparar apartado antes de cambiar de campo; las notas sin preparar no se conservan. Los textos existentes no se sustituyen.",wraplength=900).pack(anchor="w",pady=4)
    split=ttk.Panedwindow(frame,orient="horizontal")
    split.pack(fill="both",expand=True)
    left=ttk.Frame(split,width=300)
    right=ttk.Frame(split,padding=6)
    split.add(left,weight=1)
    split.add(right,weight=3)
    tree=ttk.Treeview(left,columns=("campo","estado"),show="headings",selectmode="browse",height=12)
    tree.heading("campo",text="Apartado")
    tree.heading("estado",text="Estado")
    tree.column("campo",width=240)
    tree.column("estado",width=90)
    scroll=ttk.Scrollbar(left,orient="vertical",command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y")
    tree.pack(fill="both",expand=True)
    progress=tk.StringVar()
    ttk.Label(frame,textvariable=progress).pack(anchor="w",pady=4)
    heading=tk.StringVar(value="Seleccione un apartado pendiente.")
    ttk.Label(right,textvariable=heading,wraplength=580,font=("Segoe UI",11,"bold")).pack(anchor="w")
    style=tk.StringVar(value=STYLES[0])
    mode=ttk.Combobox(right,textvariable=style,values=STYLES,state="readonly")
    mode.pack(fill="x",pady=4)
    ttk.Label(right,text="Notas constatadas del profesional").pack(anchor="w")
    notes=tk.Text(right,height=4,wrap="word")
    notes.pack(fill="x")
    library=ttk.Button(right,text="Biblioteca de expresiones")
    library.pack(anchor="e",pady=2)
    ttk.Label(right,text="Evidencias compatibles · selección expresa (máximo 8)").pack(anchor="w")
    lb=tk.Listbox(right,height=4,selectmode="multiple",exportselection=False)
    lb.pack(fill="x")
    source=tk.Text(right,height=3,wrap="word",state="disabled")
    source.pack(fill="x",pady=2)
    ttk.Label(right,text="Vista previa del apartado").pack(anchor="w")
    preview=tk.Text(right,height=5,wrap="word",state="disabled")
    preview.pack(fill="both",expand=True)
    controls=ttk.Frame(right)
    controls.pack(fill="x",pady=4)
    plans={}
    generated={}
    current={"key":None,"items":[],"loading":False,"refs":[]}
    def show(w,text):
        w.configure(state="normal");w.delete("1.0","end");w.insert("1.0",text);w.configure(state="disabled")
    def refresh():
        states=status(original,editable,report,plans)
        for i,k in enumerate(keys):
            if tree.exists(str(i)): tree.item(str(i),values=(k,states[k]))
            else: tree.insert("","end",iid=str(i),values=(k,states[k]))
        progress.set(f"{len(plans)} apartados preparados · {sum(v=='Pendiente' for v in states.values())} pendientes · {sum(v=='Manual' for v in states.values())} de cumplimentación manual")
    def inputs():
        return {"estilo":style.get(),"notas":notes.get("1.0","end-1c"),"tokens":[current["items"][i].token for i in lb.curselection()],"plantillas_pendientes":list(current["refs"])}
    def candidate():
        k=current["key"]
        return k is not None and k in editable and allowed(k,report) and not original[k].strip()
    def invalidate(*_):
        if current["loading"] or not candidate(): return
        k=current["key"]
        plans.pop(k,None)
        generated.pop(k,None)
        show(preview,"")
        refresh()
    def selected_sources(*_):
        show(source,"\n\n".join(current["items"][i].text for i in lb.curselection()))
        invalidate()
    def load(*_):
        sel=tree.selection()
        if not sel:return
        key=keys[int(sel[0])]
        if key==current["key"]:return
        current["loading"]=True
        current["key"]=key
        heading.set(key)
        ok=candidate()
        notes.configure(state="normal")
        notes.delete("1.0","end")
        lb.configure(state="normal")
        lb.delete(0,"end")
        current["items"]=evidence(db,aid,report["curso_id"],report["fecha"],report["codigo"],key) if ok and report is not None else []
        for e in current["items"]:lb.insert("end",e.label+" · "+e.token)
        p=plans.get(key)
        current["refs"]=list(p.get("plantillas_pendientes",[])) if p else []
        style.set(p["estilo"] if p else STYLES[0])
        if p:
            notes.insert("1.0",p["notas"])
            for i,e in enumerate(current["items"]):
                if e.token in p["tokens"]:lb.selection_set(i)
        elif not ok:notes.insert("1.0",original[key])
        show(source,"\n\n".join(current["items"][i].text for i in lb.curselection()))
        show(preview,generated[key][0] if key in generated else "")
        notes.configure(state="normal" if ok else "disabled")
        lb.configure(state="normal" if ok else "disabled")
        mode.configure(state="readonly" if ok else "disabled")
        for b in (library,prepare,discard):b.configure(state="normal" if ok else "disabled")
        current["loading"]=False
    def add_fragment(text,ref):
        if not candidate():raise ValueError("Apartado no editable.")
        prev=notes.get("1.0","end-1c")
        sep="\n\n" if prev.strip() else ""
        if len(prev+sep+text)>(4000 if report is not None else 5000):
            raise ValueError("El apartado excede el límite.")
        if len(current["refs"])>=32:raise ValueError("Máximo de referencias por apartado alcanzado.")
        notes.insert("end-1c",sep+text)
        current["refs"].append(ref)
        invalidate()
    library.configure(command=lambda:open_library(win,current["key"],add_fragment))
    def prepare_one():
        if not candidate():return
        try:
            k=current["key"]
            plan=inputs()
            result=build(original,editable,{k:plan},db,aid,report)
            plans[k]=plan
            generated[k]=result[k]
            show(preview,result[k][0])
            refresh()
        except ValueError as exc:
            messagebox.showerror("Informe guiado",str(exc),parent=win)
    def discard_one():
        invalidate()
        current["refs"]=[]
        notes.delete("1.0","end")
        lb.selection_clear(0,"end")
        show(source,"")
    prepare=ttk.Button(controls,text="Preparar apartado",command=prepare_one)
    prepare.pack(side="left")
    discard=ttk.Button(controls,text="Quitar preparación",command=discard_one)
    discard.pack(side="left",padx=4)
    def apply_all():
        try:
            # No aplicar resultados obsoletos ni cambios no previsualizados.
            k=current["key"]
            if k in plans and inputs()!=plans[k]:
                raise ValueError("El apartado activo ha cambiado. Prepare de nuevo su vista previa.")
            result=build(original,editable,plans,db,aid,report)
            if result!=generated:
                raise ValueError("Han cambiado las evidencias. Prepare de nuevo los apartados.")
            validate_application(original,read_values(),result)
            if not messagebox.askyesno("Insertar borrador",f"¿Insertar {len(result)} apartados preparados? Los restantes se mantienen sin cambios. No se guarda ni revisa automáticamente.",parent=win):return
            for key,(text,spec) in result.items():insert(key,text,spec)
            close()
        except ValueError as exc:
            messagebox.showerror("Informe guiado",str(exc),parent=win)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    ttk.Button(bar,text="Insertar apartados preparados",command=apply_all).pack(side="left")
    ttk.Button(bar,text="Cancelar",command=close).pack(side="right")
    tree.bind("<<TreeviewSelect>>",load)
    lb.bind("<<ListboxSelect>>",selected_sources)
    style.trace_add("write",invalidate)
    notes.bind("<KeyRelease>",invalidate)
    refresh()
    i=next(i for i,k in enumerate(keys) if k in editable and allowed(k,report) and not original[k].strip())
    tree.selection_set(str(i))
    load()

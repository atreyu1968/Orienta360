"""Panel de procedencia e historial, sin duplicar los textos del informe."""
import tkinter as tk
from tkinter import ttk
from trazabilidad import review_rows

def open_review(parent,content,values,meta,db=None,aid=None,report=None):
    rows=review_rows(db,aid,report,values,meta)
    win=tk.Toplevel(parent)
    win.title("Procedencia e historial · Local")
    win.geometry(f"{min(940,win.winfo_screenwidth()-60)}x{min(650,win.winfo_screenheight()-100)}")
    win.transient(parent)
    win.grab_set()
    def close():
        win.destroy()
        if parent.winfo_exists():parent.grab_set()
    win.protocol("WM_DELETE_WINDOW",close)
    win.bind("<Escape>",lambda e:close())
    frame=ttk.Frame(win,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Comprobación de procedencia, no validación de la exactitud profesional. Las huellas no son una firma digital.",wraplength=850).pack(anchor="w",pady=4)
    empty=sum(r[1]=="Vacío" for r in rows)
    stale=sum(bool(r[4]) for r in rows)
    ttk.Label(frame,text=f"Apartados: {len(rows)} · Vacíos: {empty} · Con evidencias que revisar: {stale}").pack(anchor="w",pady=3)
    tree=ttk.Treeview(frame,columns=("campo","estado","fuentes","plantillas"),show="headings",height=7,selectmode="browse")
    for key,label,width in (("campo","Apartado",280),("estado","Procedencia",230),("fuentes","Fuentes",70),("plantillas","Plantillas",80)):
        tree.heading(key,text=label);tree.column(key,width=width)
    tree.pack(fill="both",expand=True)
    for i,r in enumerate(rows):tree.insert("","end",iid=str(i),values=r[:4])
    ttk.Label(frame,text="Referencias y huellas del apartado seleccionado").pack(anchor="w",pady=(5,0))
    detail=tk.Text(frame,height=7,wrap="word",state="disabled")
    detail.pack(fill="both",expand=True)
    def show(widget,text):
        widget.configure(state="normal");widget.delete("1.0","end");widget.insert("1.0",text);widget.configure(state="disabled")
    def select(*_):
        ids=tree.selection()
        if not ids:return
        k,st,_,__,issues=rows[int(ids[0])]
        m=meta.get(k,{})
        lines=[st]
        if m:
            lines.extend(["Motor: "+str(m.get("motor","")),"Estilo: "+str(m.get("estilo","")),"Huella del texto: "+str(m.get("sha256_texto",""))])
            for s in m.get("fuentes",[]):lines.append("Evidencia "+s["id"]+" · "+s["fecha"]+" · "+s["sha256"])
            for p in m.get("plantillas",[]):
                ref=(p["tema"]+" · "+p["estilo"]+" · "+p["version"]) if p["tipo"]=="biblioteca" else (p["paquete"]+" · variante "+str(p["indice"]+1))
                lines.append("Plantilla "+ref+" · "+p["sha256_fragmento"])
        lines.extend(issues)
        show(detail,"\n".join(lines))
    tree.bind("<<TreeviewSelect>>",select)
    ttk.Label(frame,text="Historial guardado (últimas 100 revisiones; sin copias del texto)").pack(anchor="w",pady=(5,0))
    log=tk.Text(frame,height=6,wrap="word",state="disabled")
    log.pack(fill="both",expand=True)
    lines=[]
    for h in reversed(content.get("historial_redaccion",[])):
        lines.append("Revisión "+str(h["revision"])+(" · revisado" if h["revisado"] else " · borrador"))
        for c in h["cambios"]:
            lines.append(c["apartado"]+": "+c["antes"][:12]+" → "+c["despues"][:12]+" · procedencia "+("sí" if c["procedencia_anterior"] else "no")+" → "+("sí" if c["procedencia_actual"] else "no"))
        if not h["cambios"]:lines.append("Sin cambios narrativos.")
    show(log,"\n".join(lines) if lines else "No hay historial registrado por esta versión.")
    ttk.Button(frame,text="Cerrar",command=close).pack(anchor="e",pady=4)
    if rows:tree.selection_set("0");select()

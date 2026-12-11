"""Consulta local del catálogo curricular de FP."""
import tkinter as tk
from tkinter import ttk,messagebox
from curriculo_fp import modules
import webbrowser
def mount(tabs,allow_network=True):
    frame=ttk.Frame(tabs,padding=10)
    tabs.add(frame,text="Currículo FP")
    ttk.Label(frame,text="Catálogo inicial: referencias estatales y resúmenes; validar currículo de Canarias.",wraplength=730).pack(anchor="w")
    rows=list(modules())
    names={f"{f['nombre']} | {c['nombre']} | {m} · {v['nombre']}":v for _,_,m,f,c,v in rows}
    selected=tk.StringVar(value=next(iter(names),""))
    ttk.Combobox(frame,state="readonly",textvariable=selected,values=list(names)).pack(fill="x",pady=8)
    body=tk.Text(frame,wrap="word",height=18,state="disabled")
    body.pack(fill="both",expand=True)
    def refresh(*_):
        m=names.get(selected.get())
        body.configure(state="normal")
        body.delete("1.0","end")
        if m:
            lines=[m["nombre"],m["estado"],m["version"],""]
            for ra,r in m["ra"].items():
                lines.append(ra+" · "+r["resumen"])
                lines.extend("   "+ra+"."+ce+" — "+label for ce,label in r["ce"].items())
                lines.append("")
            body.insert("1.0","\n".join(lines))
        body.configure(state="disabled")
    def open_source():
        if not allow_network:return
        m=names.get(selected.get())
        if m and messagebox.askyesno("Fuente pública","¿Abrir el BOE en el navegador? No se envían datos del expediente.",parent=frame):
            webbrowser.open(m["fuente"])
    ttk.Button(frame,text="Consultar texto normativo",command=open_source,state="normal" if allow_network else "disabled").pack(anchor="w",pady=6)
    selected.trace_add("write",refresh)
    refresh()

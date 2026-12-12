"""Formularios administrativos DEMO. No modifican documentos existentes."""
import tkinter as tk
from tkinter import ttk,messagebox
from institution_admin import get_centre,save_centre,get_profile,save_profile,CARGOS

def _form(parent,title,fields,initial,save):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · "+title)
    win.geometry("670x410")
    win.minsize(580,350)
    win.transient(parent)
    win.grab_set()
    frame=ttk.Frame(win,padding=18)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text=title,font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios. Los cambios se aplican a nuevos informes.",wraplength=620).pack(anchor="w",pady=8)
    values={}
    for key,label,choices in fields:
        ttk.Label(frame,text=label).pack(anchor="w",pady=(5,2))
        value=tk.StringVar(win,value=initial.get(key,""))
        values[key]=value
        if choices:
            ttk.Combobox(frame,textvariable=value,values=choices,state="readonly").pack(fill="x")
        else:
            ttk.Entry(frame,textvariable=value).pack(fill="x")
    def submit():
        if not messagebox.askyesno("Confirmar","Guardar estos datos ficticios para futuros informes?",parent=win):
            return
        try:
            save({k:v.get().strip() for k,v in values.items()},initial.get("revision",0))
        except Exception:
            messagebox.showerror("Orienta360","No se guardaron los cambios. Revise los datos o vuelva a abrir la ficha.",parent=win)
            return
        messagebox.showinfo("Orienta360","Configuración guardada.",parent=win)
        win.destroy()
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=14)
    ttk.Button(bar,text="Guardar",command=submit).pack(side="right")
    ttk.Button(bar,text="Cancelar",command=win.destroy).pack(side="right",padx=8)

def open_centre(parent,connect):
    with connect() as db:
        initial=get_centre(db)
    if initial is None:
        initial={"denominacion":"FICTICIO IES DEMO","codigo":"DEMO-0001","municipio":"FICTICIO Municipio","eoep":""}
    def save(values,revision):
        with connect() as db:
            save_centre(db,**values,expected=revision)
    _form(parent,"Configuración institucional",[
        ("denominacion","Denominación del centro (FICTICIO …)",()),
        ("codigo","Código de prueba (DEMO-0000)",()),
        ("municipio","Municipio ficticio (FICTICIO …)",()),
        ("eoep","EOEP ficticio (opcional)",())
    ],initial,save)

def open_profile(parent,connect,uid,login):
    with connect() as db:
        initial=get_profile(db,uid)
    if initial is None:
        initial={"nombre":"FICTICIO Profesional","cargo":CARGOS[0]}
    def save(values,revision):
        with connect() as db:
            save_profile(db,uid,**values,expected=revision)
    _form(parent,"Ficha profesional · "+login,[
        ("nombre","Nombre profesional ficticio (FICTICIO …)",()),
        ("cargo","Cargo documental (no modifica permisos)",CARGOS)
    ],initial,save)

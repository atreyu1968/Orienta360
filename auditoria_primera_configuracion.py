"""Ejercicio gráfico de la primera configuración y retorno al lanzador."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox
from unittest.mock import patch
import lanzador
from test_primera_configuracion import SECRET,INDIVIDUAL
from auditoria_flujos import walk,only

def run(path):
    path=Path(path)
    errors=[]
    events=[]
    real_tk=tk.Tk
    real_action=lanzador.run_action
    roots=[]
    def button(root,label):
        return only((w for w in walk(root) if isinstance(w,ttk.Button) and w.cget("text")==label),label)
    def inspect(root,existing):
        try:
            create=button(root,"Primera configuración")
            enter=button(root,"Abrir sesión")
            users=button(root,"Usuarios")
            if existing:
                if not create.instate(("disabled",)) or enter.instate(("disabled",)) or users.instate(("disabled",)):
                    raise AssertionError("El lanzador no activó los accesos tras crear el almacén.")
                if not path.is_file():raise AssertionError("No se creó el archivo.")
                events.append("Configurado")
                root.quit()
            else:
                if create.instate(("disabled",)) or not enter.instate(("disabled",)) or not users.instate(("disabled",)):
                    raise AssertionError("El lanzador permite abrir un almacén inexistente.")
                events.append("Primera configuración")
                create.invoke()
        except Exception as exc:
            errors.append(str(exc))
            root.quit()
    def factory(*args,**kwargs):
        root=real_tk(*args,**kwargs)
        roots.append(root)
        root.after(100,lambda:inspect(root,False))
        root.after(20000,lambda:(errors.append("Tiempo de prueba excedido"),root.quit()))
        return root
    def action(root,name,chosen):
        if name!="crear" or Path(chosen)!=path:raise AssertionError("Acción inesperada.")
        real_action(root,name,chosen)
        root.after(100,lambda:inspect(root,True))
    try:
        with patch.object(tk,"Tk",factory),patch.object(lanzador,"default_path",return_value=path),patch.object(lanzador,"run_action",side_effect=action),patch.object(lanzador,"repeated",side_effect=[SECRET,INDIVIDUAL]),patch.object(lanzador,"ask",return_value="demo.admin"),patch.object(messagebox,"showinfo"),patch.object(messagebox,"showerror",side_effect=lambda *a,**kw:errors.append(str(a[0]))):
            lanzador.main()
    finally:
        for root in roots:
            try:root.destroy()
            except tk.TclError:pass
    if errors or events!=["Primera configuración","Configurado"]:raise AssertionError("Primera configuración: "+repr((errors,events)))
    return "Primera configuración: creación cifrada y retorno al lanzador con accesos habilitados"

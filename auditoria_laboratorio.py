"""Ejercicio gráfico del laboratorio antes de crear el almacén; respuesta simulada."""
import tkinter as tk
from tkinter import ttk,messagebox
from unittest.mock import patch
from auditoria_flujos import walk,only,press,window,put,error
from laboratorio_ui import open_lab,resource_root
from laboratorio_plantillas import approved,SLOT
from test_laboratorio_plantillas import raw
def run():
    root=tk.Tk()
    root.withdraw()
    errors=[]
    root.report_callback_exception=lambda exc,value,tb:errors.append(str(value))
    try:
        with patch.object(messagebox,"showerror",side_effect=error),patch.object(messagebox,"showinfo",return_value="ok"),patch.object(messagebox,"askyesno",return_value=True):
            open_lab(root)
            lab=window(root,"Laboratorio de plantillas genéricas")
            c=only((w for w in walk(lab) if isinstance(w,ttk.Combobox) and "coordinacion | acuerdos adoptados" in w.cget("values")),"Tema público")
            put(c,"coordinacion | acuerdos adoptados")
            root.update()
            prompt=only((w for w in walk(lab) if isinstance(w,tk.Text) and w.cget("state")=="disabled"),"Petición pública")
            text=prompt.get("1.0","end-1c")
            if SLOT not in text or "acuerdos adoptados" not in text or "Z00Z00001Z" in text:raise AssertionError("Petición incorrecta.")
            response=only((w for w in walk(lab) if isinstance(w,tk.Text) and w.cget("state")=="normal"),"Respuesta JSON")
            put(response,raw())
            press(lab,"Comprobar JSON")
            press(lab,"Guardar recurso revisado")
            if len(approved(resource_root(),"Acuerdos"))!=3:raise AssertionError("Recursos no guardados.")
            press(lab,"Cerrar")
            root.update()
            if errors:raise AssertionError("; ".join(errors))
    finally:root.destroy()
    return "Laboratorio: petición pública, respuesta simulada, revisión y guardado antes de abrir almacén"

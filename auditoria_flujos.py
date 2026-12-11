"""Prueba de operaciones desde controles Tk reales; solo almacén temporal de auditoría."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from tempfile import TemporaryDirectory
from unittest.mock import patch
from agenda import worklist
from informes import get as get_report

def walk(w):
    yield w
    for child in w.winfo_children():
        yield from walk(child)

def only(items,description):
    items=list(items)
    if len(items)!=1:
        raise AssertionError(f"{description}: se esperaba uno, encontrados {len(items)}")
    return items[0]

def press(parent,label):
    b=only((w for w in walk(parent) if isinstance(w,ttk.Button) and w.cget("text")==label),"Botón "+label)
    if b.instate(("disabled",)): raise AssertionError("Botón deshabilitado: "+label)
    b.invoke()

def window(root,title):
    return only((w for w in walk(root) if isinstance(w,tk.Toplevel) and w.title()==title),"Ventana "+title)

def page(tabs,name):
    ident=only((i for i in tabs.tabs() if tabs.tab(i,"text")==name),"Página "+name)
    tabs.select(ident)
    tabs.update()
    return tabs.nametowidget(ident)

def put(widget,value):
    if isinstance(widget,ttk.Combobox):
        if value not in widget.cget("values"):
            raise AssertionError("Opción no disponible: "+value)
        widget.set(value)
    elif isinstance(widget,tk.Text):
        widget.delete("1.0","end")
        widget.insert("1.0",value)
    else:
        widget.delete(0,"end")
        widget.insert(0,value)

def form(root,title,values):
    win=window(root,title)
    for label,value in values.items():
        lab=only((w for w in walk(win) if isinstance(w,ttk.Label) and w.cget("text")==label),"Campo "+label)
        row=lab.grid_info()["row"]
        field=only((w for w in lab.master.grid_slaves(row=row,column=1) if isinstance(w,(ttk.Entry,tk.Text))),"Control "+label)
        put(field,value(field) if callable(value) else value)
    press(win,"Guardar")
    root.update()
    if win.winfo_exists():
        raise AssertionError("El formulario no se cerró tras guardar: "+title)

def select_row(parent,ident):
    tree=only((w for w in walk(parent) if isinstance(w,ttk.Treeview)),"Tabla de registros")
    if not tree.exists(str(ident)): raise AssertionError("Registro no visible: "+str(ident))
    tree.selection_set(str(ident))
    tree.see(str(ident))
    tree.event_generate("<<TreeviewSelect>>")
    parent.update()

def error(title,message,**kwargs):
    raise AssertionError(f"Diálogo de error: {title}: {message}")

def exercise_flows(root,tabs,db):
    results=[]
    with patch.object(messagebox,"showerror",side_effect=error), patch.object(messagebox,"showinfo",return_value="ok"), patch.object(messagebox,"askyesno",return_value=True):
        actions=page(tabs,"Actuaciones y seguimiento")
        press(actions,"Nueva actuación")
        form(root,"Nueva actuación ficticia",{
            "Fecha AAAA-MM-DD":"2026-10-15",
            "Objetivo":"Objetivo sintético de auditoría",
            "Resumen":"Primera línea ficticia\nSegunda línea ficticia",
            "Acuerdos":"Acuerdo de prueba",
            "Revisión AAAA-MM-DD (opcional)":"2026-12-15"})
        row=db.execute("""SELECT intervencion_id,resumen FROM actuaciones_detalle WHERE objetivo=?""",("Objetivo sintético de auditoría",)).fetchone()
        if not row or row[1]!="Primera línea ficticia\nSegunda línea ficticia":
            raise AssertionError("No se conservó el texto multilínea.")
        iid=row[0]
        if not any(r[2]=="Revisión intervención" and r[3]==iid for r in worklist(db,1)):
            raise AssertionError("Revisión no visible en agenda.")
        results.append("Alta de actuación y aviso de agenda")
        select_row(actions,iid)
        press(actions,"Añadir seguimiento / cerrar")
        form(root,"Seguimiento ficticio",{
            "Fecha AAAA-MM-DD":"2026-10-16","Nota":"Seguimiento sintético de auditoría","Cerrar actuación":"Sí"})
        if db.execute("SELECT estado FROM intervenciones WHERE id=?",(iid,)).fetchone()[0]!="cerrada":
            raise AssertionError("Cierre no guardado.")
        if any(r[2]=="Revisión intervención" and r[3]==iid for r in worklist(db,1)):
            raise AssertionError("El aviso de actuación cerrada sigue presente.")
        results.append("Seguimiento, cierre y retirada del aviso")
        reports=page(tabs,"Informes internos")
        press(reports,"Nuevo informe")
        form(root,"Nuevo informe interno",{
            "Fecha":"2026-10-17",
            "Modelo interno":lambda w:next(v for v in w.cget("values") if v.startswith("ORI-04 |"))})
        editor=window(root,"Informe interno de demostración")
        fields=[w for w in walk(editor) if isinstance(w,tk.Text)]
        if len(fields)!=4: raise AssertionError("Campos de entrevista inesperados.")
        put(fields[1],"Información ficticia que debe conservarse")
        put(fields[2],"Contenido ficticio de auditoría 3")
        press(editor,"Informe guiado")
        wizard=window(root,"Informe guiado · Sin conexión")
        table=only((w for w in walk(wizard) if isinstance(w,ttk.Treeview)),"Apartados del asistente")
        for idx,label,note in ((0,"Motivo y objetivo","Motivo ficticio de informe guiado"),(3,"Seguimiento","Seguimiento ficticio de informe guiado")):
            table.selection_set(str(idx))
            table.event_generate("<<TreeviewSelect>>")
            root.update()
            entry=only((w for w in walk(wizard) if isinstance(w,tk.Text) and w.cget("state")=="normal"),"Notas del apartado")
            put(entry,note)
            press(wizard,"Preparar apartado")
            if table.item(str(idx),"values")[1]!="Preparado":raise AssertionError("Apartado no preparado: "+label)
        press(wizard,"Insertar apartados preparados")
        root.update()
        if wizard.winfo_exists():raise AssertionError("Informe guiado no cerrado.")
        if fields[1].get("1.0","end-1c")!="Información ficticia que debe conservarse":
            raise AssertionError("Se alteró el contenido anterior.")
        if "Motivo ficticio de informe guiado" not in fields[0].get("1.0","end-1c") or "Seguimiento ficticio de informe guiado" not in fields[3].get("1.0","end-1c"):
            raise AssertionError("Inserción conjunta incompleta.")
        press(editor,"Redacción local")
        assistant=window(root,"Redacción local · Sin conexión")
        combo=only((w for w in walk(assistant) if isinstance(w,ttk.Combobox) and "Acuerdos" in w.cget("values")),"Selector de apartado")
        put(combo,"Acuerdos")
        root.update()
        press(assistant,"Biblioteca de expresiones")
        library=window(root,"Biblioteca profesional · Sin conexión")
        choices=only((w for w in walk(library) if isinstance(w,tk.Listbox)),"Lista de temas")
        idx=next(i for i in range(choices.size()) if choices.get(i)=="Acuerdos adoptados")
        choices.selection_set(idx)
        choices.event_generate("<<ListboxSelect>>")
        root.update()
        entry=only((w for w in walk(library) if isinstance(w,tk.Text) and w.cget("state")=="normal"),"Nota constatada")
        put(entry,"Acuerdo ficticio de biblioteca confirmado.")
        press(library,"Previsualizar fragmento")
        press(library,"Añadir a notas")
        root.update()
        if library.winfo_exists(): raise AssertionError("Biblioteca no cerrada.")
        press(assistant,"Biblioteca de expresiones")
        library=window(root,"Biblioteca profesional · Sin conexión")
        press(library,"Recursos revisados")
        resource=window(root,"Recursos genéricos revisados · Local")
        options=only((w for w in walk(resource) if isinstance(w,tk.Listbox)),"Recursos revisados")
        if options.size()!=3:raise AssertionError("Recursos no disponibles.")
        options.selection_set(0)
        options.event_generate("<<ListboxSelect>>")
        root.update()
        entry=only((w for w in walk(resource) if isinstance(w,tk.Text) and w.cget("state")=="normal"),"Observación constatada")
        put(entry,"Dato ficticio añadido exclusivamente en local.")
        press(resource,"Previsualizar recurso")
        press(resource,"Añadir a notas")
        root.update()
        if resource.winfo_exists():raise AssertionError("Recurso no cerrado.")
        press(library,"Cancelar")
        root.update()
        from laboratorio_ui import resource_root
        if any("Dato ficticio añadido" in p.read_text(encoding="utf-8") for p in resource_root().glob("*.json")):
            raise AssertionError("Una observación se filtró al paquete genérico.")
        lb=only((w for w in walk(assistant) if isinstance(w,tk.Listbox)),"Lista de evidencias")
        if lb.size()!=1: raise AssertionError("Evidencias de acuerdos inesperadas.")
        lb.selection_set(0)
        lb.event_generate("<<ListboxSelect>>")
        root.update()
        press(assistant,"Generar borrador local")
        press(assistant,"Insertar en apartado")
        root.update()
        if assistant.winfo_exists(): raise AssertionError("Asistente no cerrado.")
        press(editor,"Procedencia e historial")
        panel=window(root,"Procedencia e historial · Local")
        trace=only((w for w in walk(panel) if isinstance(w,ttk.Treeview)),"Tabla de procedencia")
        row=only((trace.item(i,"values") for i in trace.get_children() if trace.item(i,"values")[0]=="Acuerdos"),"Procedencia de acuerdos")
        if tuple(map(str,row[2:4]))!=("1","2"):raise AssertionError("Referencias no visibles en panel.")
        press(panel,"Cerrar")
        root.update()
        press(editor,"Guardar y revisar")
        root.update()
        if editor.winfo_exists(): raise AssertionError("El editor no se cerró.")
        rid=db.execute("SELECT id FROM informes_demo WHERE codigo='ORI-04' ORDER BY id DESC LIMIT 1").fetchone()[0]
        report=get_report(db,1,rid)
        if report["estado"]!="revisado" or len(report["contenido"]["campos"])!=4:
            raise AssertionError("Informe no revisado o incompleto.")
        meta=report["contenido"].get("redaccion_local",{}).get("Acuerdos",{})
        if {p["tipo"] for p in meta.get("plantillas",[])}!={"biblioteca","recurso"} or not report["contenido"].get("historial_redaccion"):
            raise AssertionError("Referencias o historial no persistidos.")
        results.append("Procedencia e historial: fuente, dos plantillas y revisión guardadas")
        if len(meta.get("fuentes",[]))!=1 or "Acuerdo de prueba" not in report["contenido"]["campos"]["Acuerdos"]:
            raise AssertionError("No se guardó la redacción local con su evidencia.")
        if "Acuerdo ficticio de biblioteca confirmado." not in report["contenido"]["campos"]["Acuerdos"]:
            raise AssertionError("Fragmento de biblioteca no guardado.")
        if not {"Motivo y objetivo","Seguimiento","Acuerdos"}<=set(report["contenido"]["redaccion_local"]):
            raise AssertionError("Trazabilidad múltiple incompleta.")
        results.append("Informe guiado: dos apartados preparados, preservación de texto y trazabilidad")
        if "Dato ficticio añadido exclusivamente en local." not in report["contenido"]["campos"]["Acuerdos"]:
            raise AssertionError("Recurso revisado no incorporado al informe.")
        results.append("Recurso genérico revisado: cumplimentación local sin modificar biblioteca")
        results.append("Biblioteca: selección, cumplimentación, previsualización y guardado")
        results.append("Redacción local: selección, vista previa, inserción y trazabilidad")
        results.append("Creación, edición y revisión de informe")
        from exportacion_segura import export_root,default_name
        with TemporaryDirectory(prefix="orienta-export-") as tmp:
            for fmt,label,magic in (("pdf","PDF",b"%PDF"),("docx","Word",b"PK"),("odt","ODT / Writer",b"PK")):
                path=export_root()/default_name(fmt)
                select_row(reports,rid)
                with patch.object(filedialog,"asksaveasfilename",return_value=str(path)):
                    press(reports,label)
                if not path.is_file() or not path.read_bytes().startswith(magic):
                    raise AssertionError("No se generó "+fmt)
                results.append("Exportación "+fmt.upper())
            forbidden=Path(tmp)/default_name("pdf")
            with patch.object(filedialog,"asksaveasfilename",return_value=str(forbidden)),patch.object(messagebox,"showerror") as denied:
                press(reports,"PDF")
                denied.assert_called_once()
            if forbidden.exists():raise AssertionError("Exportación fuera de carpeta autorizada.")
            results.append("Exportación: rechazo de destino externo")
    return results

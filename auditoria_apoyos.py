"""Auditoría de informes auxiliares ESO, NEAE y medidas con controles Tk."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from auditoria_flujos import walk,only,press,window,page,put,form,select_row,error
from auditoria_modulos import check_private,absent
from informes import get as get_report
from configuracion import COMPETENCIAS
from psicopedagogia_aux import PROP,UPDATE
from neae import get as get_neae,measures
from agenda import worklist

CIAL="Z00Z00004Z"
def select_student(w):
    return next(v for v in w.cget("values") if v.startswith(CIAL+" | "))

def reviewed_annex(root,report_page,db,aid,code,day,previous=None,competency=None):
    press(report_page,"Anexo auxiliar")
    values={"Anexo de referencia":lambda w:next(v for v in w.cget("values") if v.startswith(code+" | ")), "Fecha":day}
    if previous is not None:
        values["Informe previo (actualización/acta)"]=lambda w:next(v for v in w.cget("values") if v.endswith(f" | #{previous}"))
    if competency is not None:
        values["Valoración ESO (3B/consejo)"]=lambda w:next(v for v in w.cget("values") if v.endswith(f"#{competency}"))
    form(root,"Ficha auxiliar NO OFICIAL",values)
    editor=window(root,"Informe interno de demostración")
    for i,w in enumerate(w for w in walk(editor) if isinstance(w,tk.Text)):
        if code in ("AUX-DIV-3A","AUX-DIV-3C"):
            put(w,("FICTICIO DIRECCION","FICTICIO REPRESENTANTE","DEMO-001","DEMO-DOMICILIO","DEMO-MUNICIPIO")[i])
        elif code=="AUX-EOEP-VIII":
            put(w,("FICTICIO REPRESENTANTE UNO","DEMO-001","","","DEMO-MUNICIPIO")[i])
        else:put(w,"FICTICIO TUTOR" if code=="AUX-DIV-3B" else f"Texto educativo ficticio {i+1}")
    for w in walk(editor):
        if isinstance(w,ttk.Combobox) and not w.get():
            put(w,w.cget("values")[0])
    press(editor,"Guardar y revisar")
    root.update()
    if editor.winfo_exists(): raise AssertionError("El informe auxiliar no se revisó.")
    rid=db.execute("SELECT max(id) FROM informes_demo WHERE alumno_id=? AND codigo=?",(aid,code)).fetchone()[0]
    r=get_report(db,aid,rid)
    if r["estado"]!="revisado": raise AssertionError("Informe auxiliar no revisado.")
    return rid,r

def exercise_support(root,tabs,db):
    results=[]
    with patch.object(messagebox,"showerror",side_effect=error), patch.object(messagebox,"showinfo",return_value="ok"), patch.object(messagebox,"askyesno",return_value=True):
        academic=page(tabs,"Cursos y alumnado (demo)")
        combo=only((w for w in walk(academic) if isinstance(w,ttk.Combobox)),"Grupo")
        put(combo,next(v for v in combo.cget("values") if v.startswith("1 | ")))
        root.update()
        with TemporaryDirectory(prefix="orienta-eso-") as tmp:
            path=Path(tmp)/"alumno-demo.csv"
            path.write_text("cial;nombre;apellidos\n"+CIAL+";FICTICIO CUATRO;PRUEBA\n",encoding="utf-8")
            with patch.object(filedialog,"askopenfilename",return_value=str(path)):
                press(academic,"Importar CSV ficticio")
            press(window(root,"Previsualización CSV"),"Confirmar lote")
        root.update()
        aid=db.execute("SELECT id FROM alumnado WHERE cial=?",(CIAL,)).fetchone()[0]
        tree=only((w for w in walk(academic) if isinstance(w,ttk.Treeview)),"Alumnado")
        row=only((i for i in tree.get_children() if tree.item(i,"tags")== (str(aid),)),"Alumno ESO")
        tree.selection_set(row)
        press(academic,"Expediente individual")
        root.update()
        win=window(root,"Orienta360 | Expediente individual (DEMO)")
        et=only((w for w in walk(win) if isinstance(w,ttk.Notebook)),"Expediente")
        comp=page(et,"Competencias ESO")
        press(comp,"Registrar valoración")
        form(root,"Valoración auxiliar ESO",{"Fecha":"2026-10-22",**{k:"AD" for k in COMPETENCIAS},"Observación ficticia":"Valoración manual de prueba"})
        cid=db.execute("SELECT max(id) FROM competencias_demo WHERE alumno_id=?",(aid,)).fetchone()[0]
        reports=page(et,"Informes internos")
        rid,r=reviewed_annex(root,reports,db,aid,PROP,"2026-10-23")
        update_id,u=reviewed_annex(root,reports,db,aid,UPDATE,"2026-10-24",previous=rid)
        if u["contenido"]["informe_previo"]["id"]!=rid:
            raise AssertionError("Actualización sin enlace al informe previo.")
        results.append("Informe psicopedagógico auxiliar y actualización vinculada")
        _,pdc=reviewed_annex(root,reports,db,aid,"AUX-DIV-3B","2026-10-25",competency=cid)
        if pdc["contenido"]["valoracion_origen"]["id"]!=cid or any(pdc["contenido"]["campos"][k]!="AD" for k in COMPETENCIAS):
            raise AssertionError("Valoración de competencias no recuperada.")
        results.append("Valoración ESO reutilizada en ficha auxiliar PDC")
        # Plantillas sintéticas: se comprueba la interfaz, no las coordenadas del original.
        from test_anexos_acuerdo_visual import fixture
        from hashlib import sha256
        from exportacion_segura import export_root,default_name
        for annex in ("DIV-3A","DIV-3C"):
            rid,_=reviewed_annex(root,reports,db,aid,"AUX-"+annex,"2026-10-25")
            select_row(reports,rid)
            data=fixture(annex);digest=sha256(data).hexdigest()
            with patch("anexos_acuerdo_visual.load_original",return_value=(data,digest)),patch.dict("anexos_acuerdo_visual.APPROVED",{annex:digest}):
                press(reports,"Prueba visual anexos 3A / 3B / 3C / VIII (PDF)")
            root.update()
            preview=window(root,"Anexo "+annex.removeprefix("DIV-")+" · Prueba visual ficticia · NO OFICIAL")
            save=only((w for w in walk(preview) if isinstance(w,ttk.Button) and w.cget("text")=="Guardar prueba PDF"),"Guardar prueba")
            if not save.instate(("disabled",)):raise AssertionError("Exportación visual sin confirmación.")
            check=only((w for w in walk(preview) if isinstance(w,ttk.Checkbutton)),"Confirmación visual")
            check.invoke()
            root.update()
            path=export_root()/default_name("pdf")
            with patch.object(filedialog,"asksaveasfilename",return_value=str(path)):
                press(preview,"Guardar prueba PDF")
            if not path.read_bytes().startswith(b"%PDF-"):raise AssertionError("PDF no generado.")
            press(preview,"Cerrar")
            results.append("Acuerdo "+annex+": ficha revisada, previsualización y exportación confirmada (plantilla sintética)")
        from test_consentimiento_visual import fixture as consent_fixture
        rid,_=reviewed_annex(root,reports,db,aid,"AUX-EOEP-VIII","2026-10-25")
        select_row(reports,rid)
        data=consent_fixture();digest=sha256(data).hexdigest()
        with patch("consentimiento_visual.load_original",return_value=(data,digest)),patch("consentimiento_visual.SOURCE_SHA",digest):
            press(reports,"Prueba visual anexos 3A / 3B / 3C / VIII (PDF)")
        root.update()
        preview=window(root,"Anexo VIII · Prueba visual ficticia · NO OFICIAL")
        save=only((w for w in walk(preview) if isinstance(w,ttk.Button) and w.cget("text")=="Guardar prueba PDF"),"Guardar prueba")
        if not save.instate(("disabled",)):raise AssertionError("Consentimiento exportable sin confirmación.")
        only((w for w in walk(preview) if isinstance(w,ttk.Checkbutton)),"Confirmación visual").invoke()
        root.update()
        path=export_root()/default_name("pdf")
        with patch.object(filedialog,"asksaveasfilename",return_value=str(path)):
            press(preview,"Guardar prueba PDF")
        if not path.read_bytes().startswith(b"%PDF-"):raise AssertionError("Consentimiento PDF no generado.")
        press(preview,"Cerrar")
        results.append("Consentimiento VIII: ficha revisada y exportación visual confirmada (plantilla sintética)")
        # Matriz IX: conservar elecciones explícitas y comprobar la reapertura.
        for code in ("AUX-REF-ESO","AUX-REF-PDC"):
            press(reports,"Anexo auxiliar")
            form(root,"Ficha auxiliar NO OFICIAL",{"Anexo de referencia":lambda w:next(v for v in w.cget("values") if v.startswith(code+" | ")),"Fecha":"2026-10-25"})
            editor=window(root,"Informe interno de demostración")
            for i,w in enumerate(w for w in walk(editor) if isinstance(w,tk.Text)):
                put(w,"FICTICIO DIRECCION" if i==3 else "Nota ficticia de valoración")
            for w in walk(editor):
                if isinstance(w,ttk.Combobox) and not w.get():put(w,w.cget("values")[0])
            press(editor,"Matriz de referentes IX")
            matrix=window(root,"Matriz IX · Materias y ámbitos · DEMO")
            combos=[w for w in walk(matrix) if isinstance(w,ttk.Combobox)]
            if len(combos)!=(23 if code=="AUX-REF-ESO" else 10):raise AssertionError("Matriz incompleta.")
            put(combos[0],combos[0].cget("values")[1])
            press(matrix,"Aplicar selecciones")
            press(editor,"Guardar borrador")
            rid=db.execute("SELECT max(id) FROM informes_demo WHERE alumno_id=? AND codigo=?",(aid,code)).fetchone()[0]
            m=get_report(db,aid,rid)["contenido"]["matriz_ix"]
            if len(m["materias"])!=1:raise AssertionError("Matriz no persistida.")
            select_row(reports,rid)
            press(reports,"Abrir / editar")
            editor=window(root,"Informe interno de demostración")
            press(editor,"Matriz de referentes IX")
            matrix=window(root,"Matriz IX · Materias y ámbitos · DEMO")
            combos=[w for w in walk(matrix) if isinstance(w,ttk.Combobox)]
            if combos[0].get()!=m["materias"][0]["nivel"]:raise AssertionError("Matriz no recuperada.")
            press(matrix,"Cerrar / cancelar")
            press(editor,"Guardar y revisar")
            if get_report(db,aid,rid)["estado"]!="revisado":raise AssertionError("No se revisó matriz.")
            select_row(reports,rid)
            press(reports,"Abrir / editar")
            editor=window(root,"Informe interno de demostración")
            press(editor,"Matriz de referentes IX")
            matrix=window(root,"Matriz IX · Materias y ámbitos · DEMO")
            if any(not w.instate(("disabled",)) for w in walk(matrix) if isinstance(w,ttk.Combobox)):raise AssertionError("Matriz revisada editable.")
            press(matrix,"Cerrar / cancelar")
            press(editor,"Cerrar")
            results.append("Matriz "+code+": selección, guardado, reapertura y bloqueo tras revisión")
        mf=page(et,"Medidas educativas")
        press(mf,"Nueva propuesta")
        form(root,"Nueva propuesta ficticia",{"Fecha":"2026-10-26","Tipo":"Apoyo educativo","Barreras observadas":"Barrera ficticia",
          "Objetivos":"Objetivo ficticio","Acciones":"Acción ficticia","Revisión opcional AAAA-MM-DD":"2026-12-01"})
        mid=db.execute("SELECT max(id) FROM medidas_demo WHERE alumno_id=?",(aid,)).fetchone()[0]
        select_row(mf,mid)
        press(mf,"Registrar revisión / estado")
        form(root,"Revisión ficticia",{"Fecha":"2026-10-27","Estado":"en_aplicacion","Resultado":"En progreso",
          "Justificación y evidencias":"Evidencias ficticias","Próxima revisión AAAA-MM-DD":"2026-12-02"})
        if not any(r[2]=="Revisión medida" and r[3]==mid for r in worklist(db,1)):
            raise AssertionError("Medida sin revisión programada.")
        results.append("Medida educativa: propuesta y aplicación")
        win.destroy()
        nf=page(tabs,"Censo NEAE")
        press(nf,"Alta de seguimiento")
        form(root,"Seleccionar expediente",{"Alumno":select_student,"Fecha":"2026-10-28"})
        form(root,"Seguimiento NEAE ficticio",{"Estado":"seguimiento",
          "Informe de prueba":lambda w:next(v for v in w.cget("values") if v.startswith(f"#{update_id} | ")),
          "Necesidades educativas":"Necesidad ficticia","Respuesta educativa":"Apoyo ficticio","Próxima revisión":"2026-12-03","Fundamento del plazo":"Acuerdo ficticio"})
        nid=db.execute("SELECT id FROM neae_demo WHERE alumno_id=?",(aid,)).fetchone()[0]
        if get_neae(db,aid,nid)[0][3]!=update_id or not any(m[0]==mid for m in measures(db,aid,nid)):
            raise AssertionError("NEAE no recupera informe o medidas del curso.")
        check_private(db,"Revisión NEAE",nid)
        select_row(nf,nid)
        press(nf,"Revisar / cerrar")
        form(root,"Seguimiento NEAE ficticio",{"Fecha":"2026-11-28","Estado":"cerrado","Próxima revisión":"","Nota de revisión o cierre":"Cierre ficticio"})
        absent(db,"Revisión NEAE",nid)
        if len(get_neae(db,aid,nid)[1])!=2: raise AssertionError("Historial NEAE incompleto.")
        results.append("NEAE: informe vinculado, medidas, revisión reservada y cierre")
    return results

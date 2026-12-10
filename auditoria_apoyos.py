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
        put(w,"FICTICIO TUTOR" if code=="AUX-DIV-3B" else f"Texto educativo ficticio {i+1}")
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

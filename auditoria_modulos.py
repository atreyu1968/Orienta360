"""Auditoría de módulos por sus controles gráficos, sin expedientes reales."""
import tkinter as tk
from tkinter import ttk,messagebox
from unittest.mock import patch
from auditoria_flujos import walk,only,press,window,page,put,form,select_row,error
from agenda import worklist
from institucional import statistics

def existing_student(w):
    return next(v for v in w.cget("values") if v.startswith("Z00Z00001Z |"))

def latest(db,table):
    # Nombres internos constantes, nunca derivados de entradas del usuario.
    if table not in ("asistencia_casos_demo","vocacion_demo","tutoria_demo","entidades_demo","coordinacion_demo","protocolos_demo"):
        raise ValueError("Tabla no prevista")
    row=db.execute(f"SELECT max(id) FROM {table}").fetchone()
    if not row or row[0] is None: raise AssertionError("Registro no creado: "+table)
    return row[0]

def check_private(db,kind,i):
    row=only((r for r in worklist(db,1) if r[2]==kind and r[3]==i),"Aviso "+kind)
    if row[4] is not None or row[5]!="":
        raise AssertionError("Identidad expuesta en la agenda: "+kind)

def absent(db,kind,i):
    if any(r[2]==kind and r[3]==i for r in worklist(db,1)):
        raise AssertionError("Aviso no retirado: "+kind)

def exercise_modules(root,tabs,db):
    results=[]
    with patch.object(messagebox,"showerror",side_effect=error), patch.object(messagebox,"showinfo",return_value="ok"), patch.object(messagebox,"askyesno",return_value=True):
        academic=page(tabs,"Cursos y alumnado (demo)")
        combo=only((w for w in walk(academic) if isinstance(w,ttk.Combobox)),"Selector de grupo")
        put(combo,next(v for v in combo.cget("values") if v.startswith("2 | ")))
        root.update()
        press(academic,"Probar CSV de ejemplo")
        preview=window(root,"Previsualización CSV")
        press(preview,"Confirmar lote")
        root.update()
        if db.execute("""SELECT count(*) FROM matriculas m JOIN alumnado a ON a.id=m.alumno_id
          WHERE m.curso_id=1 AND m.grupo_id=2 AND a.cial IN ('Z00Z00002Z','Z00Z00003Z')""").fetchone()[0]!=2:
            raise AssertionError("Lote CSV no importado.")
        results.append("Importación CSV y dos matrículas verificadas")
        # Absentismo: alta, resumen, seguimiento y cierre.
        af=page(tabs,"Absentismo y continuidad")
        press(af,"Nuevo seguimiento")
        form(root,"Nuevo seguimiento ficticio",{"Alumno":existing_student,"Fecha":"2026-10-19","Objetivo":"Objetivo de asistencia ficticio","Próxima revisión":"2026-12-20"})
        aid=latest(db,"asistencia_casos_demo")
        check_private(db,"Revisión asistencia",aid)
        select_row(af,aid)
        press(af,"Resumen asistencia")
        form(root,"Resumen de asistencia ficticio",{"Fecha de revisión":"2026-11-15","Desde":"2026-10-19","Hasta":"2026-11-13",
          "Sesiones computadas":"80","Injustificadas":"12","Fuente DEMO-":"DEMO-EKADE","Nota":"Resumen sintético"})
        if db.execute("SELECT sesiones,injustificadas FROM asistencia_eventos_demo WHERE caso_id=?",(aid,)).fetchone()!=(80,12):
            raise AssertionError("Recuento de asistencia incorrecto.")
        select_row(af,aid)
        press(af,"Anotar actuación")
        form(root,"Actuación de seguimiento ficticia",{"Fecha":"2026-11-16","Actuación":"Cierre del seguimiento","Nota":"Cierre ficticio"})
        absent(db,"Revisión asistencia",aid)
        results.append("Absentismo: resumen, cierre y agenda reservada")
        # Orientación vocacional: plan y decisión explícita, informe derivado.
        vf=page(tabs,"Orientación vocacional")
        press(vf,"Nuevo plan")
        form(root,"Nuevo plan de orientación ficticio",{"Alumno":existing_student,"Fecha":"2026-10-20","Intereses expresados":"Intereses ficticios",
          "Preferencias expresadas":"Preferencias ficticias","Objetivo del plan":"Objetivo ficticio","Próxima revisión":"2026-12-21"})
        vid=latest(db,"vocacion_demo")
        check_private(db,"Revisión orientación",vid)
        select_row(vf,vid)
        press(vf,"Anotar actuación")
        form(root,"Actuación vocacional ficticia",{"Fecha":"2026-11-17","Actuación":"Decisión expresada","Itinerario":"FP Grado Superior","Información y valoración":"Decisión ficticia comunicada"})
        select_row(vf,vid)
        press(vf,"Crear informe")
        form(root,"Crear informe de orientación",{"Fecha":"2026-11-18"})
        from informes import get as get_report
        rid=db.execute("SELECT max(id) FROM informes_demo WHERE codigo='ORI-09'").fetchone()[0]
        report=get_report(db,1,rid)
        if report["estado"]!="borrador" or report["contenido"]["plan_vocacional"]["id"]!=vid:
            raise AssertionError("Informe vocacional sin procedencia.")
        if "FP Grado Superior" not in report["contenido"]["campos"]["Decisión expresada y próximos pasos"]:
            raise AssertionError("Decisión no recuperada.")
        results.append("Orientación vocacional: decisión explícita e informe derivado")
        # Protocolos: prueba administrativa ficticia sin contenido sensible.
        pf=page(tabs,"Protocolos reservados")
        press(pf,"Nuevo registro")
        form(root,"Constancia auxiliar ficticia",{"Alumno":existing_student,"Fecha":"2026-10-21","Referencia DEMO-":"DEMO-PROT-AUD",
          "Versión oficial consultada":"Versión de prueba","Revisión opcional":"2026-12-22","Fundamento del plazo":"Acuerdo ficticio"})
        pid=latest(db,"protocolos_demo")
        check_private(db,"Revisión reservada",pid)
        select_row(pf,pid)
        press(pf,"Anotar actuación")
        form(root,"Registrar actuación ficticia",{"Fecha":"2026-11-19","Actuación":"Cierre comunicado","Referencia DEMO-":"DEMO-PROT-CIERRE","Nota administrativa ficticia":"Constancia ficticia"})
        absent(db,"Revisión reservada",pid)
        results.append("Protocolos: constancia auxiliar, cierre y agenda reservada")
        # Plan de acción tutorial y evaluación.
        tf=page(tabs,"Tutoría y coordinación")
        inner=only((w for w in walk(tf) if isinstance(w,ttk.Notebook)),"Pestañas de tutoría")
        act=page(inner,"Acción tutorial")
        press(act,"Nueva actividad")
        form(root,"Nueva actividad ficticia",{"Fecha prevista":"2026-11-20","Título":"Actividad colectiva ficticia","Objetivo":"Objetivo tutorial ficticio"})
        tid=latest(db,"tutoria_demo")
        select_row(act,tid)
        press(act,"Evaluar / cancelar")
        form(root,"Evaluar o cancelar actividad",{"Fecha":"2026-11-20","Valoración / motivo":"Valoración ficticia","Participaciones (opcional)":"20"})
        absent(db,"Acción tutorial",tid)
        stats=statistics(db,1,"2026-11-01","2026-11-30")["totales"]
        if stats["Actividades tutoriales realizadas"]!=1 or stats["Participaciones registradas en actividades tutoriales"]!=20:
            raise AssertionError("Indicadores de memoria incorrectos.")
        results.append("Tutoría: actividad, evaluación e indicadores de memoria")
        directory=page(inner,"Directorio")
        press(directory,"Nueva entidad ficticia")
        form(root,"Entidad de prueba",{"Nombre":"FICTICIO EOEP AUDITORIA","Contacto DEMO-":"DEMO-EOEP"})
        coord=page(inner,"Coordinación externa")
        press(coord,"Registrar coordinación")
        form(root,"Coordinación ya realizada (ficticia)",{"Fecha":"2026-11-23","Ámbito":existing_student,"Finalidad":"Finalidad ficticia","Acuerdos":"Acuerdos ficticios","Revisión opcional":"2026-12-23"})
        cid=latest(db,"coordinacion_demo")
        check_private(db,"Revisión coordinación",cid)
        select_row(coord,cid)
        press(coord,"Completar revisión")
        form(root,"Constancia de revisión",{"Fecha":"2026-11-24","Acuerdos de seguimiento":"Revisión ficticia"})
        absent(db,"Revisión coordinación",cid)
        results.append("Directorio y coordinación individual: revisión reservada")
    return results

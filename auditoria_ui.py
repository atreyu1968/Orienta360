"""Prueba gráfica integral con SQLCipher y datos sintéticos, requiere escritorio Tk.
Ejecutar en un entorno gráfico de pruebas: python auditoria_ui.py.
No utiliza almacenes, perfiles ni documentos del usuario.
"""
import json
import os
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from secure_demo import create,exclusive,open_checked
from autenticacion import bootstrap,authenticate,add_user,logout
from navegacion import go_to
from auditoria_flujos import exercise_flows
from auditoria_modulos import exercise_modules
from auditoria_apoyos import exercise_support
import orienta360

ORIENTADOR={"Inicio y agenda","Cursos y alumnado (demo)","Biblioteca documental","Originales oficiales","Censo NEAE",
 "Protocolos reservados","Absentismo y continuidad","Orientación vocacional","Tutoría y coordinación","Plan y memoria","Currículo FP"}
ADMIN={"Biblioteca documental","Originales oficiales","Configuración","Auditoría técnica"}
EXPEDIENTE={"Historial académico","Actuaciones y seguimiento","Solicitudes","Representantes","Adjuntos de prueba","Informes internos",
 "Identificación","Competencias ESO","Referentes ESO","Medidas educativas"}

def walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from walk(child)
def tabs_of(container):
    notebooks=[w for w in walk(container) if isinstance(w,ttk.Notebook)]
    if not notebooks:
        raise AssertionError("No se encontró el cuaderno de páginas.")
    return notebooks[0]
def names(notebook):
    return {notebook.tab(i,"text") for i in notebook.tabs()}
def button(container,label):
    matches=[w for w in walk(container) if isinstance(w,ttk.Button) and w.cget("text")==label]
    if len(matches)!=1:
        raise AssertionError("Botón ausente o duplicado: "+label)
    return matches[0]
def exercise(db,session,expected):
    real_tk=tk.Tk
    roots=[]
    errors=[]
    visited=[]
    detail=[]
    flows=[]
    def factory(*args,**kwargs):
        root=real_tk(*args,**kwargs)
        roots.append(root)
        def report(exc,value,tb):
            errors.append(f"{exc.__name__}: {value}")
        root.report_callback_exception=report
        def inspect():
            try:
                root.update_idletasks()
                notebook=tabs_of(root)
                actual=names(notebook)
                if actual!=expected:
                    raise AssertionError(f"Páginas del perfil: faltan {expected-actual}, sobran {actual-expected}")
                if session.role=="orientador" and notebook.tab(notebook.select(),"text")!="Inicio y agenda":
                    raise AssertionError("La agenda no es la página inicial.")
                for name in sorted(expected):
                    if not go_to(notebook,name):
                        raise AssertionError("No se puede abrir "+name)
                    root.update()
                    visited.append(name)
                public_buttons=["Consultar fuente pública","Descargar / actualizar","Abrir copia local","Fuente oficial"]
                if session.role=="orientador":public_buttons.extend(["Decreto 169/2026","Consultar texto normativo"])
                for label in public_buttons:
                    matches=[w for w in walk(root) if isinstance(w,ttk.Button) and w.cget("text")==label]
                    if not matches or any(not w.instate(("disabled",)) for w in matches):
                        raise AssertionError("Acceso externo disponible en sesión cifrada: "+label)
                if session.role=="orientador":
                    flows.append("Sesión cifrada: accesos públicos externos deshabilitados")
                    button(root,"Buscar expediente").invoke()
                    root.update()
                    windows=[w for w in walk(root) if isinstance(w,tk.Toplevel) and "Expediente individual" in w.title()]
                    if len(windows)!=1:
                        raise AssertionError("No se abrió el expediente individual.")
                    win=windows[0]
                    tabs=tabs_of(win)
                    actual=names(tabs)
                    if actual!=EXPEDIENTE:
                        raise AssertionError(f"Páginas del expediente: faltan {EXPEDIENTE-actual}, sobran {actual-EXPEDIENTE}")
                    for name in sorted(EXPEDIENTE):
                        if not go_to(tabs,name):
                            raise AssertionError("No se puede abrir "+name)
                        root.update()
                        detail.append(name)
                    flows.extend(exercise_flows(root,tabs,db))
                    win.destroy()
                    flows.extend(exercise_modules(root,notebook,db))
                    flows.extend(exercise_support(root,notebook,db))
                else:
                    if go_to(notebook,"Censo NEAE") or go_to(notebook,"Protocolos reservados"):
                        raise AssertionError("Acceso no autorizado visible.")
                    if any(isinstance(w,ttk.Button) and w.cget("text")=="Buscar expediente" for w in walk(root)):
                        raise AssertionError("Acceso a expediente visible para administrador.")
            except Exception as exc:
                errors.append(f"{type(exc).__name__}: {exc}")
            finally:
                root.destroy()
        root.after(100,inspect)
        return root
    try:
        with patch.object(tk,"Tk",factory):
            orienta360.main(db,session=session)
    finally:
        for root in roots:
            try: root.destroy()
            except tk.TclError: pass
    if errors:
        raise AssertionError("\n".join(errors))
    if set(visited)!=expected:
        raise AssertionError("No se completó el recorrido.")
    return {"role":session.role,"pages":visited,"expediente":detail,"flujos":flows}
def run():
    secret="Frase de prueba grafica del almacén"
    admin="Frase de prueba grafica administrador"
    orient="Frase de prueba grafica orientador"
    with TemporaryDirectory(prefix="orienta-ui-") as tmp, patch.dict(os.environ,{"LOCALAPPDATA":tmp}):
        from auditoria_laboratorio import run as lab_test
        lab_result=lab_test()
        from auditoria_primera_configuracion import run as setup_test
        setup_result=setup_test(Path(tmp)/"primer-arranque"/"orienta-demo.db")
        path=Path(tmp)/"ui.db"
        with exclusive(path):
            create(path,secret)
            db=open_checked(path,secret)
            try:
                bootstrap(db,"admin-demo",admin)
                s=authenticate(db,"admin-demo",admin)
                try:
                    add_user(db,s,"orient-demo",orient,"orientador")
                    results=[exercise(db,s,ADMIN)]
                finally: logout(db,s)
                s=authenticate(db,"orient-demo",orient)
                try: results.append(exercise(db,s,ORIENTADOR))
                finally: logout(db,s)
                from auditoria_sesion import exercise_idle
                s=authenticate(db,"orient-demo",orient)
                try: results[-1]["flujos"].append(exercise_idle(db,s))
                finally: logout(db,s)
            finally: db.close()
    return {"ok":True,"laboratorio":lab_result,"primera_configuracion":setup_result,"profiles":results,"scope":"Montaje, navegación y operaciones seleccionadas de actuación, informes, importación, asistencia, orientación, protocolos, tutoría, coordinación, evaluación psicopedagógica auxiliar, competencias y NEAE; solo datos sintéticos."}
if __name__=="__main__":
    try:
        result=run()
    except Exception:
        import traceback
        result={"ok":False,"traceback":traceback.format_exc()}
    out=json.dumps(result,ensure_ascii=False,indent=2)
    Path("auditoria-ui.json").write_text(out,encoding="utf-8")
    print(out)
    raise SystemExit(0 if result["ok"] else 1)

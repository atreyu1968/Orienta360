"""Escritorio profesional DEMO. Sin almacenamiento de expedientes en disco."""
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk,messagebox

def open_desktop(parent,client):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Escritorio profesional DEMO")
    win.geometry("1080x620")
    win.minsize(760,480)
    win.transient(parent)
    win.grab_set()
    outer=ttk.Frame(win,padding=16)
    outer.pack(fill="both",expand=True)
    status=tk.StringVar(win,value="Identifíquese con su cuenta profesional.")
    ttk.Label(outer,text="Orienta360 · Profesional",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(outer,text="Solo datos ficticios · "+client.url).pack(anchor="w",pady=4)
    ttk.Label(outer,textvariable=status,wraplength=950).pack(anchor="w",pady=6)
    body=ttk.Frame(outer)
    body.pack(fill="both",expand=True)
    results=queue.Queue()
    busy=False
    signed=False
    last=time.monotonic()
    generation=0
    controls=[]
    def wipe():
        nonlocal generation
        generation+=1
        for child in body.winfo_children():
            child.destroy()
        controls.clear()
    def activity(_=None):
        nonlocal last
        last=time.monotonic()
    def set_busy(value):
        nonlocal busy
        busy=value
        for control in controls:
            if control.winfo_exists():
                control.configure(state="disabled" if value else "normal")
    def run(action,done):
        if busy:
            return
        set_busy(True)
        current=generation
        def worker():
            try:
                results.put((True,action()))
            except Exception:
                results.put((False,None))
        def poll():
            try:
                ok,value=results.get_nowait()
            except queue.Empty:
                win.after(100,poll)
                return
            set_busy(False)
            if current!=generation:
                return
            if ok:
                activity()
                done(value)
            else:
                lock("Acceso no disponible. Inicie sesión nuevamente.")
        threading.Thread(target=worker,daemon=True).start()
        win.after(100,poll)
    def lock(reason):
        nonlocal signed
        signed=False
        wipe()
        status.set(reason)
        # Ocultar los datos antes de intentar revocar la sesión remota.
        def logout():
            try:
                client.logout()
            except Exception:
                pass
        run(logout,lambda _:login_screen())
    def login_screen():
        nonlocal signed
        signed=False
        wipe()
        ttk.Label(body,text="Usuario profesional").pack(anchor="w",pady=(12,3))
        username=ttk.Entry(body,width=40)
        username.pack(anchor="w")
        ttk.Label(body,text="Contraseña").pack(anchor="w",pady=(12,3))
        password=ttk.Entry(body,width=40,show="•")
        password.pack(anchor="w")
        def submit():
            user,secret=username.get().strip(),password.get()
            password.delete(0,"end")
            if not user or not secret:
                status.set("Introduzca usuario y contraseña.")
                return
            status.set("Comprobando identidad…")
            def authenticate():
                client.login(user,secret)
                return client.list_expedients()
            run(authenticate,lambda data:workspace(data,user))
        button=ttk.Button(body,text="Iniciar sesión",command=submit)
        button.pack(anchor="w",pady=12)
        controls.extend((username,password,button))
        password.bind("<Return>",lambda _:submit())
        username.focus_set()
    def workspace(initial,user):
        nonlocal signed
        signed=True
        wipe()
        status.set("Sesión iniciada: "+user)
        bar=ttk.Frame(body)
        bar.pack(fill="x",pady=4)
        panes=ttk.Panedwindow(body,orient="horizontal")
        panes.pack(fill="both",expand=True)
        left,right=ttk.Frame(panes,padding=6),ttk.Frame(panes,padding=6)
        panes.add(left,weight=1)
        panes.add(right,weight=2)
        ttk.Label(left,text="Mis expedientes").pack(anchor="w")
        ttk.Label(right,text="Informes del expediente").pack(anchor="w")
        students=ttk.Treeview(left,columns=("cial","name","access"),show="headings",selectmode="browse")
        reports=ttk.Treeview(right,columns=("title","year","state","access"),show="headings",selectmode="browse")
        for tree,columns in ((students,(("cial","CIAL",105),("name","Alumno ficticio",160),("access","Permiso",80))),
                (reports,(("title","Informe",180),("year","Curso",85),("state","Estado",85),("access","Permiso",80)))):
            for col,label,width in columns:
                tree.heading(col,text=label)
                tree.column(col,width=width,minwidth=60)
            tree.pack(fill="both",expand=True)
        detail=ttk.Label(right,text="",wraplength=480)
        detail.pack(fill="x",pady=8)
        next_students=None
        next_reports=None
        current_student=None
        def clear(tree):
            children=tree.get_children()
            if children:
                tree.delete(*children)
        def show_students(data):
            nonlocal next_students,current_student,next_reports
            clear(students)
            clear(reports)
            detail.configure(text="")
            current_student=next_reports=None
            for item in data["items"]:
                students.insert("","end",iid=str(item["id"]),values=(item["cial"] or "",item["nombre"]+" "+item["apellidos"],"Edición" if item["editar"] else "Lectura"))
            next_students=data["next"]
        def show_reports(data):
            nonlocal next_reports
            clear(reports)
            detail.configure(text="")
            for item in data["items"]:
                reports.insert("","end",iid=str(item["id"]),values=(item["titulo"],f"{item['inicio']}/{item['fin']}",item["estado"],"Edición" if item["editar"] else "Lectura"))
            next_reports=data["next"]
        def load_selected():
            nonlocal current_student
            selection=students.selection()
            if not selection or busy:
                return
            current_student=int(selection[0])
            clear(reports)
            detail.configure(text="")
            run(lambda:client.list_reports(current_student),show_reports)
        def read_selected():
            selection=reports.selection()
            if not selection or busy:
                return
            detail.configure(text="")
            def show(data):
                value=data["contenido"]
                # Solo presentar las opciones sintéticas de esta versión.
                demo=value.get("demo","Sin contenido DEMO") if isinstance(value,dict) else "Sin contenido DEMO"
                detail.configure(text=f"{data['titulo']} · Revisión {data['revision']} · {demo}")
            run(lambda:client.read_report(int(selection[0])),show)
        def page_students():
            if next_students is not None:
                run(lambda:client.list_expedients(next_students),show_students)
        def page_reports():
            if current_student is not None and next_reports is not None:
                run(lambda:client.list_reports(current_student,next_reports),show_reports)
        for frame,label,action in ((bar,"Actualizar",lambda:run(client.list_expedients,show_students)),
            (bar,"Cerrar sesión",lambda:lock("Sesión cerrada.")),(left,"Abrir expediente",load_selected),
            (left,"Página siguiente",page_students),(right,"Consultar informe",read_selected),(right,"Página siguiente",page_reports)):
            b=ttk.Button(frame,text=label,command=action)
            b.pack(side="left",padx=3) if frame==bar else b.pack(fill="x",pady=2)
            controls.append(b)
        show_students(initial)
    def tick():
        if signed and not busy and time.monotonic()-last>=240:
            lock("Sesión bloqueada por inactividad.")
        win.after(1000,tick)
    def close():
        if busy:
            return
        wipe()
        run(lambda:client.logout(),lambda _:win.destroy()) if client.token else win.destroy()
    win.bind("<ButtonPress>",activity)
    win.bind("<KeyPress>",activity)
    win.protocol("WM_DELETE_WINDOW",close)
    login_screen()
    tick()

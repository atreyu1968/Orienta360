"""Lanzador gráfico local. SOLO datos de demostración.
Las operaciones de usuarios se ejecutan fuera del escritorio SQL restringido,
con autorización individual explícita y bloqueo exclusivo del almacén.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from pathlib import Path
from demo_cifrada import default_path
from secure_demo import exclusive,create,open_checked
from autenticacion import (has_users,bootstrap,authenticate,require,logout,users,
                           add_user,set_active,change_password,login_name,secret_check,ROLES)
from mantenimiento import maintenance
from sesion_segura import SessionGuard

class Cancelled(Exception): pass
def ask(root,title,label,secret=False,initial=""):
    value=simpledialog.askstring(title,label,parent=root,show="*" if secret else "",initialvalue=initial)
    if value is None: raise Cancelled()
    return value
def repeated(root,label):
    a=ask(root,"Frase de paso",label,True)
    b=ask(root,"Confirmación","Repita la frase de paso.",True)
    if a!=b: raise ValueError("Las frases no coinciden.")
    return a
def login(root,db,allow_bootstrap=False):
    if not has_users(db):
        if not allow_bootstrap: raise PermissionError("No hay cuentas inicializadas.")
        if not messagebox.askyesno("Primera cuenta","Crear la primera cuenta administradora de prueba. ¿Continuar?",parent=root):
            raise Cancelled()
        bootstrap(db,ask(root,"Administrador inicial","Nombre de usuario de prueba"),repeated(root,"Frase individual de 16 a 256 caracteres"))
    for _ in range(3):
        session=authenticate(db,ask(root,"Inicio de sesión","Usuario"),ask(root,"Inicio de sesión","Frase de paso individual",True))
        if session is not None: return session
        messagebox.showwarning("Acceso rechazado","Compruebe las credenciales o el bloqueo temporal.",parent=root)
    raise PermissionError("Acceso rechazado.")
def manage(root,db,session):
    require(db,session,True)
    win=tk.Toplevel(root)
    win.title("Orienta360 · Administración de cuentas ficticias")
    win.geometry("670x400")
    win.grab_set()
    ttk.Label(win,text="Usuarios locales · No utilizar datos reales",padding=10).pack(anchor="w")
    table=ttk.Treeview(win,columns=("usuario","perfil","estado"),show="headings",selectmode="browse")
    for col,w in zip(("usuario","perfil","estado"),(200,150,110)):
        table.heading(col,text=col.capitalize())
        table.column(col,width=w)
    table.pack(fill="both",expand=True,padx=10,pady=5)
    def refresh():
        table.delete(*table.get_children())
        for uid,name,role,active in users(db,session):
            table.insert("","end",iid=str(uid),values=(name,role,"Activa" if active else "Desactivada"))
    def guarded(action):
        try:
            guard.ensure()
            action()
            guard.ensure()
            refresh()
        except Cancelled: pass
        except Exception:
            if guard.timer.closed:return
            messagebox.showerror("Operación rechazada","Compruebe la autorización, los datos y las credenciales.",parent=win)
    def add():
        def run():
            name=ask(win,"Nueva cuenta","Usuario de prueba")
            role=ask(win,"Perfil","Escriba administrador u orientador.",initial="orientador").strip()
            if role not in ROLES: raise ValueError()
            password=repeated(win,"Frase individual de 16 a 256 caracteres")
            guard.ensure()
            add_user(db,session,name,password,role)
        guarded(run)
    def status(active):
        sel=table.selection()
        if sel and messagebox.askyesno("Confirmar","¿Cambiar el estado de la cuenta seleccionada?",parent=win):
            guarded(lambda:set_active(db,session,int(sel[0]),active))
    bar=ttk.Frame(win,padding=10)
    bar.pack(fill="x")
    for label,cmd in (("Alta",add),("Activar",lambda:status(True)),("Desactivar",lambda:status(False)),("Cerrar",lambda:guard.close())):
        ttk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
    refresh()
    guard=SessionGuard(win,300)
    win.protocol("WM_DELETE_WINDOW",guard.close)
    root.wait_window(win)
def path_state(raw):
    """Distinguish first use from an existing file without opening or creating it."""
    if not raw.strip():return "invalid"
    try:
        p=Path(raw).expanduser()
        if p.suffix.lower()!=".db":return "invalid"
        if p.is_file():return "existing"
        if p.exists() or p.is_symlink():return "invalid"
        return "missing"
    except (OSError,ValueError,RuntimeError):return "invalid"

def storage_secret(root,path):
    """Solo el almacén predeterminado provisionado usa DPAPI; otros conservan su clave manual."""
    from provision_windows import credential_path, read_initial
    if path == default_path().resolve() and credential_path(path).is_file():
        return read_initial(path)["almacen"]
    return ask(root,"Almacén cifrado","Frase de paso del almacén",True)

def run_action(root,action,path):
    state=path_state(str(path))
    if action=="crear" and state!="missing":raise ValueError("Seleccione un archivo nuevo.")
    if action!="crear" and state!="existing":raise ValueError("Seleccione un almacén existente.")
    path=Path(path).expanduser().resolve()
    if action in ("copia","restaurar"):
        dest=filedialog.asksaveasfilename(parent=root,defaultextension=".db",filetypes=[("Almacén cifrado","*.db")],
            title="Nueva ruta (no se sobrescribe ningún archivo)")
        if not dest: raise Cancelled()
        if not messagebox.askyesno("Copia cifrada","La copia conserva la clave del almacén y las cuentas. Elija una ubicación institucional autorizada, no sincronizada. ¿Continuar?",parent=root): raise Cancelled()
        maintenance(path,dest,storage_secret(root,path),ask(root,"Administrador","Usuario administrador"),
                    ask(root,"Administrador","Frase de paso individual",True),restore=action=="restaurar")
        messagebox.showinfo("Operación completada","Nueva copia cifrada validada. No se ha sobrescrito ningún archivo.",parent=root)
        return
    if action=="crear":
        secret=repeated(root,"Frase de paso del almacén (16–256 caracteres)")
        secret_check(secret)
        if chr(0) in secret: raise ValueError("Frase no válida.")
        name=login_name(ask(root,"Administrador inicial","Nombre de usuario de prueba"))
        individual=repeated(root,"Frase de paso individual (16–256 caracteres)")
        secret_check(individual)
        if individual==secret: raise ValueError("Utilice frases distintas para el almacén y la cuenta.")
        path.parent.mkdir(parents=True,exist_ok=True)
        with exclusive(path):
            create(path,secret)
            db=open_checked(path,secret)
            try:
                bootstrap(db,name,individual)
            finally: db.close()
        messagebox.showinfo("Almacén creado","Almacén y cuenta inicial creados. Pulse Usuarios para dar de alta al orientador; después podrá abrir su sesión.",parent=root)
        return
    with exclusive(path):
        db=open_checked(path,storage_secret(root,path))
        session=None
        try:
            session=login(root,db,allow_bootstrap=True)
            if action=="usuarios": manage(root,db,session)
            elif action=="clave":
                change_password(db,session,ask(root,"Contraseña individual","Frase de paso actual",True),repeated(root,"Nueva frase de paso individual"))
                messagebox.showinfo("Contraseña","Contraseña individual cambiada. La clave del almacén no cambia.",parent=root)
            elif action=="abrir":
                root.destroy()
                from orienta360 import main as desktop
                desktop(db,session=session)
            else: raise ValueError("Acción desconocida.")
        finally:
            try:
                if session is not None: logout(db,session)
            finally: db.close()

def main():
    root=tk.Tk()
    root.title("Orienta360 0.37.2 · Acceso local")
    root.geometry("690x575")
    root.minsize(570,350)
    frame=ttk.Frame(root,padding=20)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Orienta360",font=("Segoe UI",24,"bold")).pack(anchor="w")
    ttk.Label(frame,text="DEMO CIFRADA · Exclusivamente datos ficticios",font=("Segoe UI",11,"bold")).pack(anchor="w",pady=6)
    ttk.Label(frame,text="El instalador prepara el almacén local automáticamente. Abra sesión con su usuario y contraseña individual. Para otros almacenes use Buscar.",wraplength=550).pack(anchor="w",pady=4)
    path=tk.StringVar(value=str(default_path()))
    row=ttk.Frame(frame)
    row.pack(fill="x",pady=6)
    ttk.Entry(row,textvariable=path).pack(side="left",fill="x",expand=True)
    def browse():
        p=filedialog.askopenfilename(parent=root,filetypes=[("Almacén cifrado","*.db"),("Todos","*")])
        if p: path.set(p)
    ttk.Button(row,text="Buscar",command=browse).pack(side="left",padx=4)
    status=tk.StringVar()
    ttk.Label(frame,textvariable=status,wraplength=620,font=("Segoe UI",10,"bold")).pack(anchor="w",pady=4)
    selected=[]
    def choose(action):
        state=path_state(path.get())
        if (action=="crear" and state!="missing") or (action!="crear" and state!="existing"):
            messagebox.showwarning("Almacén", "Seleccione un archivo nuevo para configurar o un almacén existente para acceder.",parent=root)
            refresh_state()
            return
        selected.append((action,path.get()))
        root.quit()
    grid=ttk.Frame(frame)
    grid.pack(fill="x",pady=8)
    actions={}
    for i,(label,action) in enumerate((("Abrir sesión","abrir"),("Primera configuración","crear"),("Usuarios","usuarios"),("Cambiar contraseña individual","clave"),("Crear copia cifrada","copia"),("Restaurar a archivo nuevo","restaurar"))):
        b=ttk.Button(grid,text=label,command=lambda a=action:choose(a))
        b.grid(row=i//2,column=i%2,sticky="ew",padx=4,pady=4)
        actions[action]=b
    def refresh_state(*_):
        state=path_state(path.get())
        status.set({"missing":"No existe un almacén en esta ruta. Pulse Primera configuración para crearlo.","existing":"Archivo localizado. Pulse Abrir sesión o Usuarios. Se comprobarán sus credenciales.","invalid":"Ruta no válida. Indique un archivo .db local."}[state])
        for action,b in actions.items():
            b.configure(state="normal" if (state=="missing" if action=="crear" else state=="existing") else "disabled")
    path.trace_add("write",refresh_state)
    refresh_state()
    for i in range(2): grid.columnconfigure(i,weight=1)
    def show_initial():
        try:
            from provision_windows import read_initial
            selected_path=Path(path.get()).resolve()
            if selected_path != default_path().resolve(): raise ValueError("Solo almacén predeterminado")
            values=read_initial(selected_path)
            win=tk.Toplevel(root)
            win.title("Credenciales iniciales DEMO")
            ttk.Label(win,text="Solo para pruebas. Custodie las claves y cierre esta ventana.",padding=10).pack()
            for k,v in values.items():
                if k=="almacen": continue
                ttk.Label(win,text=k).pack()
                entry=ttk.Entry(win,width=60)
                entry.insert(0,v)
                entry.configure(state="readonly")
                entry.pack(padx=10,pady=4)
            ttk.Button(win,text="Cerrar",command=win.destroy).pack(pady=10)
            win.after(60000,win.destroy)
        except Exception:
            messagebox.showerror("Credenciales","No hay credenciales iniciales accesibles para esta cuenta de Windows.",parent=root)
    ttk.Button(frame,text="Consultar credenciales iniciales DEMO",command=show_initial).pack(fill="x",pady=4)
    from laboratorio_ui import open_lab
    from recursos_publicos_ui import open_public_library
    from ia_local_demo_ui import open_demo as open_ai_demo
    footer=ttk.Frame(frame)
    footer.pack(fill="x",pady=8)
    ttk.Button(footer,text="Laboratorio de plantillas genéricas",command=lambda:open_lab(root)).pack(side="left")
    ttk.Button(footer,text="Salir",command=root.quit).pack(side="right")
    ttk.Button(frame,text="IA local experimental (solo casos sintéticos)",command=lambda:open_ai_demo(root)).pack(fill="x",pady=4)
    ttk.Button(frame,text="Recursos públicos y originales oficiales",command=lambda:open_public_library(root)).pack(fill="x",pady=4)
    root.protocol("WM_DELETE_WINDOW",root.quit)
    while True:
        selected.clear()
        root.mainloop()
        if not selected:break
        root.withdraw()
        try: run_action(root,*selected[0])
        except Cancelled: pass
        except Exception:
            # No exponer detalles del motor ni credenciales.
            try: root.winfo_exists()
            except tk.TclError:
                root=tk.Tk();root.withdraw()
                messagebox.showerror("Operación rechazada","No se pudo completar la sesión. Abra de nuevo Orienta360.",parent=root)
                root.destroy()
                return
            messagebox.showerror("Operación rechazada","Compruebe la ruta, las credenciales, el bloqueo y las dependencias. Si creó un almacén sin terminar la cuenta inicial, abra la sesión para completarla.",parent=root)
        try:
            if not root.winfo_exists():return
            root.deiconify()
            refresh_state()
        except tk.TclError:return
    try: root.destroy()
    except tk.TclError: pass

if __name__=="__main__":
    import sys
    if len(sys.argv)==3 and sys.argv[1]=="--self-test":
        from smoke_distribucion import main as self_test
        raise SystemExit(self_test(sys.argv[2]))
    if sys.argv[1:]==["--provision"]:
        from provision_windows import main as provision_main
        raise SystemExit(provision_main())
    if len(sys.argv)!=1:
        raise SystemExit(2)
    main()

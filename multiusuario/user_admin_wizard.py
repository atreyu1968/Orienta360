"""Panel local de usuarios y permisos DEMO.
La conexión administrativa se inyecta desde el asistente elevado.
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from user_admin import list_users,create_user,disable_user,reset_password,list_students,list_access,set_access
from group_permissions_wizard import open_group_permissions
from institution_wizard import open_profile

def open_users(parent,connect):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Profesionales y expedientes DEMO")
    win.geometry("990x610")
    win.minsize(760,470)
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Profesionales y permisos por expediente",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios · Administración local").pack(anchor="w",pady=6)
    panes=ttk.Panedwindow(frame,orient="horizontal")
    panes.pack(fill="both",expand=True)
    left=ttk.Frame(panes,padding=8)
    right=ttk.Frame(panes,padding=8)
    panes.add(left,weight=1)
    panes.add(right,weight=2)
    users=ttk.Treeview(left,columns=("login","role","state"),show="headings",selectmode="browse")
    students=ttk.Treeview(right,columns=("cial","name","access"),show="headings",selectmode="browse")
    for tree,columns in ((users,(("login","Usuario",140),("role","Rol",100),("state","Estado",75))),
                         (students,(("cial","CIAL",110),("name","Alumno ficticio",160),("access","Permiso",110)))):
        for col,title,width in columns:
            tree.heading(col,text=title)
            tree.column(col,width=width,minwidth=60)
        tree.pack(fill="both",expand=True)
    def selected_user():
        selected=users.selection()
        if not selected:
            raise ValueError("Seleccione un profesional")
        return int(selected[0])
    def reload_access():
        selected=users.selection()
        if students.get_children():
            students.delete(*students.get_children())
        if not selected:
            return
        uid=int(selected[0])
        with connect() as db:
            rows=list_students(db)
            permissions={r[0]:"Edición" if r[3] else "Lectura" for r in list_access(db,uid)}
        for sid,cial,name,last in rows:
            students.insert("","end",iid=str(sid),values=(cial or "",name+" "+last,permissions.get(sid,"Sin acceso")))
    def refresh():
        previous=users.selection()
        with connect() as db:
            rows=list_users(db)
        if users.get_children():
            users.delete(*users.get_children())
        for uid,login,role,active in rows:
            users.insert("","end",iid=str(uid),values=(login,role,"Activo" if active else "Baja"))
        if previous and users.exists(previous[0]):
            users.selection_set(previous[0])
        reload_access()
    def guarded(action):
        try:
            action()
        except Exception:
            messagebox.showerror("Orienta360","No se ha podido completar la operación. Compruebe el estado antes de repetirla.",parent=win)
    def new():
        login=simpledialog.askstring("Alta de profesional","Identificador ficticio (3 a 40 caracteres, minúsculas):",parent=win)
        if not login:
            return
        with connect() as db:
            uid,password=create_user(db,login.strip())
        # Mostrar solo una vez, sin fichero ni copia automática al portapapeles.
        messagebox.showinfo("Credencial inicial","Usuario: "+login.strip()+"\nContraseña: "+password+"\nEntregar por un canal seguro. No se volverá a mostrar.",parent=win)
        refresh()
    def disable():
        uid=selected_user()
        if messagebox.askyesno("Baja","Desactivar definitivamente al orientador seleccionado?",parent=win):
            with connect() as db:
                changed=disable_user(db,uid)
            if not changed:
                messagebox.showwarning("Orienta360","No se ha modificado el usuario.",parent=win)
            refresh()
    def reset():
        uid=selected_user()
        if not messagebox.askyesno("Restablecer contraseña","Generar una nueva contraseña y cerrar todas las sesiones del orientador seleccionado?",parent=win):
            return
        with connect() as db:
            password=reset_password(db,uid)
        messagebox.showinfo("Nueva credencial","Contraseña: "+password+"\nEntregar por un canal seguro. No se volverá a mostrar.",parent=win)
        refresh()
    def change(mode):
        uid=selected_user()
        selected=students.selection()
        if not selected:
            raise ValueError("Seleccione un expediente")
        if not messagebox.askyesno("Permisos","Aplicar el permiso "+mode+" al expediente seleccionado?",parent=win):
            return
        with connect() as db:
            set_access(db,uid,int(selected[0]),mode)
        reload_access()
    def group_permissions():
        uid=selected_user()
        login,role,state=users.item(str(uid),"values")
        if role!="orientador" or state!="Activo":
            raise ValueError("Seleccione un orientador activo")
        open_group_permissions(win,connect,uid,login,reload_access)
    def profile():
        uid=selected_user()
        login,role,state=users.item(str(uid),"values")
        if role!="orientador" or state!="Activo":
            raise ValueError("Seleccione un orientador activo")
        open_profile(win,connect,uid,login)
    ttk.Button(left,text="Ficha profesional",command=lambda:guarded(profile)).pack(fill="x",pady=4)
    users.bind("<<TreeviewSelect>>",lambda event:guarded(reload_access))
    buttons=ttk.Frame(left)
    buttons.pack(fill="x",pady=8)
    for label,action in (("Alta",new),("Baja",disable),("Restablecer clave",reset),("Actualizar",refresh)):
        ttk.Button(buttons,text=label,command=lambda a=action:guarded(a)).pack(side="left",padx=2)
    buttons=ttk.Frame(right)
    buttons.pack(fill="x",pady=8)
    for label,mode in (("Lectura","lectura"),("Edición","edicion"),("Retirar acceso","ninguno")):
        ttk.Button(buttons,text=label,command=lambda m=mode:guarded(lambda:change(m))).pack(side="left",padx=2)
    ttk.Button(right,text="Conceder permisos por grupo",command=lambda:guarded(group_permissions)).pack(fill="x",pady=4)
    guarded(refresh)

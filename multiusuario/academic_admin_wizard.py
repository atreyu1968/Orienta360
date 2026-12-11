"""Panel local de cursos y expedientes ficticios. Solo DEMO."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from academic_admin import list_courses, create_course, activate_course, close_course, create_student, student_history
from user_admin import list_students
from group_admin_wizard import open_groups

def open_academic(parent,connect):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Organización académica DEMO")
    win.geometry("990x650")
    win.minsize(720,460)
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Organización académica",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios · No introducir datos de alumnado real").pack(anchor="w",pady=8)
    tabs=ttk.Notebook(frame)
    tabs.pack(fill="both",expand=True)
    courses_page=ttk.Frame(tabs,padding=10)
    students_page=ttk.Frame(tabs,padding=10)
    tabs.add(courses_page,text="Cursos académicos")
    tabs.add(students_page,text="Alumnado e historial")
    def table(parent,columns,height=10):
        tree=ttk.Treeview(parent,columns=tuple(c[0] for c in columns),show="headings",selectmode="browse",height=height)
        for key,label,width in columns:
            tree.heading(key,text=label)
            tree.column(key,width=width,minwidth=60)
        tree.pack(fill="both",expand=True)
        return tree
    courses=table(courses_page,(("year","Curso académico",180),("state","Estado",140)))
    students=table(students_page,(("cial","CIAL ficticio",160),("name","Identificación",260)),6)
    ttk.Label(students_page,text="Historial de informes por curso").pack(anchor="w",pady=(10,4))
    history=table(students_page,(("year","Curso",100),("title","Informe",240),("state","Estado",100),("revision","Revisión",80)),6)
    def clear(tree):
        children=tree.get_children()
        if children:
            tree.delete(*children)
    def selected(tree):
        rows=tree.selection()
        if not rows:
            raise ValueError("Seleccione una fila")
        return int(rows[0])
    def reload_history():
        clear(history)
        if not students.selection():
            return
        with connect() as db:
            rows=student_history(db,selected(students))
        for rid,start,end,title,state,revision in rows:
            history.insert("","end",iid=str(rid),values=(f"{start}/{end}",title,state,revision))
    def refresh():
        previous=students.selection()
        with connect() as db:
            cr=list_courses(db)
            sr=list_students(db)
        clear(courses)
        clear(students)
        for cid,start,end,state in cr:
            courses.insert("","end",iid=str(cid),values=(f"{start}/{end}",state.capitalize()))
        for sid,cial,name,last in sr:
            students.insert("","end",iid=str(sid),values=(cial or "",name+" "+last))
        if previous and students.exists(previous[0]):
            students.selection_set(previous[0])
        reload_history()
    def guarded(action):
        try:
            action()
        except Exception:
            messagebox.showerror("Orienta360","Operación no completada. Compruebe los datos, los duplicados y el estado del curso.",parent=win)
    def new_course():
        year=simpledialog.askinteger("Curso académico","Año inicial del curso:",minvalue=1900,maxvalue=2200,parent=win)
        if year is None:
            return
        with connect() as db:
            create_course(db,year)
        refresh()
    def activate():
        cid=selected(courses)
        if messagebox.askyesno("Activar curso","Activar el curso seleccionado? Solo puede existir un curso activo.",parent=win):
            with connect() as db:
                activate_course(db,cid)
            refresh()
    def close():
        cid=selected(courses)
        if messagebox.askyesno("Cerrar curso","Cerrar el curso seleccionado sin eliminar informes? No se podrá reabrir desde este panel.",parent=win):
            with connect() as db:
                close_course(db,cid)
            refresh()
    def new_student():
        cial=simpledialog.askstring("Expediente ficticio","CIAL de prueba, formato Z00Z00001A:",parent=win)
        if not cial:
            return
        with connect() as db:
            create_student(db,cial.strip().upper())
        refresh()
    def buttons(page,actions):
        bar=ttk.Frame(page)
        bar.pack(fill="x",pady=8)
        for label,action in actions:
            ttk.Button(bar,text=label,command=lambda a=action:guarded(a)).pack(side="left",padx=4)
    buttons(courses_page,(("Nuevo curso",new_course),("Activar",activate),("Cerrar curso",close),("Grupos y matrículas",lambda:open_groups(win,connect)),("Actualizar",refresh)))
    buttons(students_page,(("Nuevo expediente ficticio",new_student),("Actualizar",refresh)))
    students.bind("<<TreeviewSelect>>",lambda event:guarded(reload_history))
    guarded(refresh)

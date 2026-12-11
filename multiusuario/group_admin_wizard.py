"""Panel local de grupos y matrículas DEMO."""
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog,filedialog
from pathlib import Path
from academic_admin import list_courses
from user_admin import list_students
from enrollment_academic import list_groups,create_group,assign_group,group_students
from academic_csv import import_group

def open_groups(parent,connect):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Grupos y matrículas DEMO")
    win.geometry("980x610")
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Grupos y matrículas",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios. Seleccione el curso académico.").pack(anchor="w",pady=6)
    course=ttk.Combobox(frame,state="readonly")
    course.pack(fill="x")
    with connect() as db:
        rows=list_courses(db)
    course_ids=[r[0] for r in rows]
    course["values"]=[f"{r[1]}/{r[2]} · {r[3]}" for r in rows]
    if rows:
        course.current(next((i for i,r in enumerate(rows) if r[3]=="activo"),0))
    panes=ttk.Panedwindow(frame,orient="horizontal")
    panes.pack(fill="both",expand=True,pady=8)
    def tree(parent,columns):
        t=ttk.Treeview(parent,columns=tuple(c[0] for c in columns),show="headings",selectmode="browse")
        for key,label,width in columns:
            t.heading(key,text=label)
            t.column(key,width=width,minwidth=60)
        t.pack(fill="both",expand=True)
        return t
    left=ttk.Frame(panes,padding=6)
    right=ttk.Frame(panes,padding=6)
    panes.add(left,weight=2)
    panes.add(right,weight=1)
    groups=tree(left,(("code","Grupo",90),("teaching","Enseñanza",90),("level","Nivel",210),("count","Alumnos",65)))
    students=tree(right,(("cial","CIAL",120),("name","Alumno ficticio",160)))
    def cid():
        i=course.current()
        if i<0:
            raise ValueError("Seleccione curso")
        return course_ids[i]
    def gid():
        if not groups.selection():
            raise ValueError("Seleccione grupo")
        return int(groups.selection()[0])
    def clear(t):
        if t.get_children():
            t.delete(*t.get_children())
    def reload_students():
        clear(students)
        if not groups.selection():
            return
        with connect() as db:
            items=group_students(db,cid(),gid())
        for sid,cial,name in items:
            students.insert("","end",iid=str(sid),values=(cial,name))
    def refresh():
        previous=groups.selection()
        clear(groups)
        clear(students)
        if course.current()<0:
            return
        with connect() as db:
            items=list_groups(db,cid())
        for group_id,teaching,level,code,count in items:
            groups.insert("","end",iid=str(group_id),values=(code,teaching,level,count))
        if previous and groups.exists(previous[0]):
            groups.selection_set(previous[0])
        reload_students()
    def guarded(action):
        try:
            action()
        except Exception:
            messagebox.showerror("Orienta360","No se completó la operación. Revise el curso, grupo, permisos y duplicados.",parent=win)
    def new():
        teaching=simpledialog.askstring("Enseñanza","ESO, BACH, FPB, CFGM, CFGS u OTRAS:",parent=win)
        if not teaching:
            return
        level=simpledialog.askstring("Nivel","Nivel o denominación ficticia del ciclo:",parent=win)
        if not level:
            return
        code=simpledialog.askstring("Grupo","Código de grupo:",parent=win)
        if not code:
            return
        with connect() as db:
            create_group(db,cid(),teaching.strip().upper(),level,code.strip().upper())
        refresh()
    def assign():
        group_id=gid()
        course_id=cid()
        cial=simpledialog.askstring("Matrícula o traslado","CIAL ficticio de un expediente existente:",parent=win)
        if not cial:
            return
        with connect() as db:
            row=db.execute("SELECT id FROM orienta.alumnado WHERE cial=%s",(cial.strip().upper(),)).fetchone()
        if not row:
            raise ValueError("Expediente no disponible")
        if messagebox.askyesno("Confirmar","Asignar este alumno al grupo seleccionado? Si tiene otro grupo en este curso se registrará un traslado.",parent=win):
            with connect() as db:
                assign_group(db,row[0],course_id,group_id)
            refresh()
    def csv_import():
        group_id=gid()
        course_id=cid()
        path=filedialog.askopenfilename(parent=win,filetypes=[("CSV UTF-8","*.csv")])
        if not path:
            return
        with Path(path).open("rb") as f:
            raw=f.read(262145)
        with connect() as db:
            counts=import_group(db,course_id,group_id,raw,preview=True)
        summary="\n".join(f"{key}: {value}" for key,value in counts.items())
        if counts["conflictos"]:
            messagebox.showwarning("Conflictos detectados",summary+"\nNo se han aplicado cambios.",parent=win)
            return
        if messagebox.askyesno("Confirmar importación",summary+"\nAplicar matrículas?",parent=win):
            with connect() as db:
                result=import_group(db,course_id,group_id,raw,preview=False)
            messagebox.showinfo("Importación completada","\n".join(f"{k}: {v}" for k,v in result.items()),parent=win)
            refresh()
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=8)
    for label,action in (("Nuevo grupo",new),("Matricular o trasladar",assign),("Importar CSV",csv_import),("Actualizar",refresh)):
        ttk.Button(bar,text=label,command=lambda a=action:guarded(a)).pack(side="left",padx=4)
    course.bind("<<ComboboxSelected>>",lambda event:guarded(refresh))
    groups.bind("<<TreeviewSelect>>",lambda event:guarded(reload_students))
    guarded(refresh)

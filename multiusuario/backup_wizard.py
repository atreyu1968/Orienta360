"""Panel local de copias DEMO. Sin restauración destructiva ni exportación."""
import queue
import threading
import tkinter as tk
from tkinter import ttk,messagebox
from backup_windows import create_backup
from restore_verify import list_backups,verify_backup

def open_backups(parent,root):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Copias de seguridad DEMO")
    win.geometry("920x530")
    win.minsize(680,440)
    win.transient(parent)
    frame=ttk.Frame(win,padding=16)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Copias de seguridad",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Copias locales cifradas · Vinculadas a este equipo · Solo datos ficticios").pack(anchor="w",pady=6)
    table=ttk.Treeview(frame,columns=("date","size","status"),show="headings",selectmode="browse")
    for col,label,width in (("date","Fecha UTC",220),("size","Tamaño",110),("status","Estado registrado",300)):
        table.heading(col,text=label)
        table.column(col,width=width)
    table.pack(fill="both",expand=True)
    status=tk.StringVar(win,value="Seleccione una copia para verificar su restauración.")
    ttk.Label(frame,textvariable=status,wraplength=700).pack(anchor="w",pady=8)
    progress=ttk.Progressbar(frame,mode="indeterminate")
    progress.pack(fill="x")
    bar=ttk.Frame(frame)
    bar.pack(fill="x",pady=8)
    busy=False
    results=queue.Queue()
    def refresh():
        previous=table.selection()
        children=table.get_children()
        if children:
            table.delete(*children)
        for name,date,size,state in list_backups(root):
            display=date
            if len(date)==23:
                display=f"{date[:4]}-{date[4:6]}-{date[6:8]} {date[9:11]}:{date[11:13]}:{date[13:15]}"
            table.insert("","end",iid=name,values=(display,f"{size/1048576:.2f} MiB",state))
        if previous and table.exists(previous[0]):
            table.selection_set(previous[0])
    def guarded_refresh():
        try:
            refresh()
        except Exception:
            messagebox.showerror("Orienta360","No se pudo leer el directorio privado de copias.",parent=win)
    def close():
        if busy:
            messagebox.showwarning("Orienta360","Hay una operación activa. Cierre al finalizar.",parent=win)
        else:
            win.destroy()
    def run(action,label):
        nonlocal busy
        if busy:
            return
        busy=True
        status.set(label)
        for b in buttons:
            b.configure(state="disabled")
        progress.start(10)
        def worker():
            try:
                results.put((True,action()))
            except Exception:
                results.put((False,None))
        def poll():
            nonlocal busy
            try:
                ok,value=results.get_nowait()
            except queue.Empty:
                win.after(150,poll)
                return
            busy=False
            progress.stop()
            for b in buttons:
                b.configure(state="normal")
            guarded_refresh()
            if ok:
                status.set("Operación completada: restauración de prueba correcta.")
                if isinstance(value,dict):
                    detail="\n".join(f"{key}: {count}" for key,count in value.items())
                    messagebox.showinfo("Verificación completada",detail,parent=win)
                else:
                    messagebox.showinfo("Copia completada","Copia cifrada y restauración de prueba completadas.",parent=win)
            else:
                status.set("Operación no completada. No se ha sustituido la base activa.")
                messagebox.showerror("Orienta360","Revise el espacio disponible, los servicios y la integridad de la copia.",parent=win)
        threading.Thread(target=worker,daemon=False).start()
        win.after(150,poll)
    def verify():
        selected=table.selection()
        if not selected:
            messagebox.showwarning("Orienta360","Seleccione una copia.",parent=win)
            return
        name=selected[0]
        if messagebox.askyesno("Verificar","Restaurar una copia temporal para verificarla, sin sustituir la base activa?",parent=win):
            run(lambda:verify_backup(root,name),"Comprobando copia seleccionada…")
    buttons=[]
    for label,action in (("Nueva copia",lambda:run(lambda:create_backup(root),"Generando y verificando copia…")),("Verificar seleccionada",verify),("Actualizar listado",guarded_refresh)):
        button=ttk.Button(bar,text=label,command=action)
        button.pack(side="left",padx=3)
        buttons.append(button)
    ttk.Button(bar,text="Cerrar",command=close).pack(side="right")
    win.protocol("WM_DELETE_WINDOW",close)
    guarded_refresh()

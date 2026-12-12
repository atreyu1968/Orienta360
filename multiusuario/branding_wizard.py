import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from io import BytesIO
from PIL import Image,ImageTk
from branding import normalize,MAX_SOURCE,SLOTS
from branding_admin import get_branding,save_branding

def open_branding(parent,connect):
    with connect() as db:
        initial=get_branding(db)
    logos={slot:initial[slot] for slot in SLOTS}
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Identidad gráfica DEMO")
    win.geometry("740x440")
    win.transient(parent)
    win.grab_set()
    panel=ttk.Frame(win,padding=18)
    panel.pack(fill="both",expand=True)
    ttk.Label(panel,text="Logotipos institucionales",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(panel,text="Seleccione imágenes locales autorizadas, sin datos personales. Solo se aplicarán a informes nuevos; los documentos seguirán marcados como DEMO NO OFICIAL.",wraplength=690).pack(anchor="w",pady=8)
    photos={}
    labels={}
    def refresh(slot):
        if logos[slot] is None:
            photos.pop(slot,None)
            labels[slot].configure(image="",text="Sin logotipo")
        else:
            with Image.open(BytesIO(logos[slot])) as img:
                preview=img.copy()
                preview.thumbnail((240,80))
                photos[slot]=ImageTk.PhotoImage(preview,master=win)
            labels[slot].configure(image=photos[slot],text="")
    def choose(slot):
        path=filedialog.askopenfilename(parent=win,filetypes=[("Imágenes PNG o JPEG","*.png *.jpg *.jpeg")])
        if not path:
            return
        try:
            with open(path,"rb") as stream:
                candidate=normalize(stream.read(MAX_SOURCE+1))
            logos[slot]=candidate
            refresh(slot)
        except Exception:
            messagebox.showerror("Orienta360","Imagen no admitida. Use PNG o JPEG de hasta 4 MiB.",parent=win)
    def remove(slot):
        logos[slot]=None
        refresh(slot)
    for slot,title in (("gobierno","Gobierno de Canarias"),("centro","Centro educativo")):
        row=ttk.Frame(panel)
        row.pack(fill="x",pady=6)
        ttk.Label(row,text=title,width=22).pack(side="left")
        labels[slot]=ttk.Label(row,width=24)
        labels[slot].pack(side="left",padx=8)
        ttk.Button(row,text="Cargar",command=lambda k=slot:choose(k)).pack(side="left",padx=3)
        ttk.Button(row,text="Quitar",command=lambda k=slot:remove(k)).pack(side="left",padx=3)
        refresh(slot)
    def submit():
        if not messagebox.askyesno("Confirmar","Guardar estos logotipos para nuevos informes DEMO?",parent=win):
            return
        try:
            with connect() as db:
                save_branding(db,logos,initial["revision"])
        except Exception:
            messagebox.showerror("Orienta360","No se guardaron los cambios. Revise la configuración y vuelva a abrir.",parent=win)
            return
        win.destroy()
    ttk.Button(panel,text="Guardar configuración",command=submit).pack(anchor="e",pady=12)

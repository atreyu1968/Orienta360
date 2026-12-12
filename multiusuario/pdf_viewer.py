"""Visor embebido en el editor: se destruye con el espacio de trabajo."""
import tkinter as tk
from tkinter import ttk
from PIL import ImageTk
from pdf_memory import MemoryPDF

def mount_viewer(parent,data,on_activity=lambda:None):
    frame=ttk.Frame(parent)
    document=MemoryPDF(data)
    frame.pack(fill="both",expand=True)
    index=0
    zoom=tk.StringVar(frame,value="100 %")
    status=tk.StringVar(frame)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    panel=ttk.Frame(frame)
    panel.pack(fill="both",expand=True)
    canvas=tk.Canvas(panel,height=320,background="#E2E8F0",highlightthickness=0)
    vertical=ttk.Scrollbar(panel,orient="vertical",command=canvas.yview)
    horizontal=ttk.Scrollbar(panel,orient="horizontal",command=canvas.xview)
    canvas.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
    panel.rowconfigure(0,weight=1)
    panel.columnconfigure(0,weight=1)
    canvas.grid(row=0,column=0,sticky="nsew")
    vertical.grid(row=0,column=1,sticky="ns")
    horizontal.grid(row=1,column=0,sticky="ew")
    photo=None
    def draw(*_):
        nonlocal photo
        on_activity()
        try:
            scale=int(zoom.get().split()[0])/100
            image=document.image(index,scale)
            try:
                photo=ImageTk.PhotoImage(image,master=frame)
            finally:
                image.close()
            canvas.delete("all")
            canvas.create_image(8,8,anchor="nw",image=photo)
            canvas.configure(scrollregion=(0,0,photo.width()+16,photo.height()+16))
            canvas.xview_moveto(0)
            canvas.yview_moveto(0)
            status.set(f"Página {index+1} de {document.count}")
        except Exception:
            photo=None
            canvas.delete("all")
            status.set("No se pudo representar esta página")
        back.configure(state="normal" if index else "disabled")
        next_button.configure(state="normal" if index+1<document.count else "disabled")
    def move(step):
        nonlocal index
        index=max(0,min(document.count-1,index+step))
        draw()
    def destroy(event):
        nonlocal photo
        if event.widget is frame:
            photo=None
            document.close()
    def wheel(event):
        on_activity()
        canvas.yview_scroll(-1 if event.delta>0 else 1,"units")
        return "break"
    frame.bind("<Destroy>",destroy,add="+")
    canvas.bind("<MouseWheel>",wheel)
    back=ttk.Button(bar,text="Anterior",command=lambda:move(-1))
    back.pack(side="left")
    next_button=ttk.Button(bar,text="Siguiente",command=lambda:move(1))
    next_button.pack(side="left",padx=4)
    ttk.Label(bar,textvariable=status).pack(side="left",padx=5)
    scale=ttk.Combobox(bar,textvariable=zoom,values=("50 %","75 %","100 %","125 %","150 %","200 %"),width=7,state="readonly")
    scale.pack(side="right")
    scale.bind("<<ComboboxSelected>>",draw)
    draw()
    return frame

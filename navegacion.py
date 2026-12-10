"""Navegación lateral; reutiliza las páginas existentes y sus controles de acceso."""
import tkinter as tk
from tkinter import ttk
ORDER=(
 ("Inicio y agenda","Inicio y agenda"),
 ("Cursos y alumnado (demo)","Alumnado y expedientes"),
 ("Censo NEAE","Censo NEAE"),
 ("Absentismo y continuidad","Absentismo y continuidad"),
 ("Orientación vocacional","Orientación vocacional"),
 ("Tutoría y coordinación","Tutoría y coordinación"),
 ("Protocolos reservados","Protocolos reservados"),
 ("Plan y memoria","Plan y memoria"),
 ("Biblioteca documental","Biblioteca documental"),
 ("Originales oficiales","Originales oficiales"),
 ("Currículo FP","Currículo FP · consulta"),
 ("Configuración","Configuración"),
 ("Auditoría técnica","Auditoría técnica"),
)
AGENDA_DESTINATIONS={
 "Revisión NEAE":"Censo NEAE",
 "Revisión reservada":"Protocolos reservados",
 "Revisión asistencia":"Absentismo y continuidad",
 "Revisión orientación":"Orientación vocacional",
 "Acción tutorial":"Tutoría y coordinación",
 "Revisión coordinación":"Tutoría y coordinación",
}
def ordered_pages(pages):
    """pages: iterable de (id de pestaña, título real). No crea páginas."""
    rank={name:i for i,(name,_) in enumerate(ORDER)}
    labels=dict(ORDER)
    return [(ident,labels.get(name,name)) for ident,name in sorted(pages,key=lambda p:rank.get(p[1],len(rank)))]
def go_to(tabs,name):
    for ident in tabs.tabs():
        if tabs.tab(ident,"text")==name and tabs.tab(ident,"state")!="disabled":
            tabs.select(ident)
            return True
    return False
def attach(parent,tabs):
    # La lista solo incluye páginas ya montadas por el escritorio autorizado.
    pages=ordered_pages((i,tabs.tab(i,"text")) for i in tabs.tabs() if tabs.tab(i,"state")!="disabled")
    nav=ttk.Frame(parent,padding=(8,8,6,8))
    nav.pack(fill="both",expand=True)
    ttk.Label(nav,text="ÁREAS DE TRABAJO",style="NavHeading.TLabel").pack(anchor="w",pady=(0,8))
    box=ttk.Frame(nav)
    box.pack(fill="both",expand=True)
    listing=tk.Listbox(box,exportselection=False,activestyle="dotbox",selectmode="browse",
      font=("Segoe UI",10),width=26,background="#f2f5f8",foreground="#20384d",
      selectbackground="#24496c",selectforeground="white",relief="flat",highlightthickness=1,
      highlightbackground="#d9e2ec",highlightcolor="#24496c")
    scroll=ttk.Scrollbar(box,orient="vertical",command=listing.yview)
    scroll.pack(side="right",fill="y")
    listing.configure(yscrollcommand=scroll.set)
    listing.pack(side="left",fill="both",expand=True)
    for _,label in pages: listing.insert("end",label)
    def select(_=None):
        sel=listing.curselection()
        if sel:
            ident=pages[sel[0]][0]
            if tabs.select()!=ident:
                tabs.select(ident)
    def sync(_=None):
        ident=tabs.select()
        for i,(candidate,_) in enumerate(pages):
            if candidate==ident:
                listing.selection_clear(0,"end")
                listing.selection_set(i)
                listing.activate(i)
                listing.see(i)
                break
    listing.bind("<<ListboxSelect>>",select)
    listing.bind("<Return>",select)
    tabs.bind("<<NotebookTabChanged>>",sync,add="+")
    sync()
    return listing

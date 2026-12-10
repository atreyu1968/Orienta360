"""Orienta360 0.1: catálogo de demostración. No recoge datos personales."""
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser

EOEP = "https://www.gobiernodecanarias.org/educacion/web/servicios/eoep/instrucciones-de-organizacion-y-funcionamiento/"
DIV = "https://www.gobiernodecanarias.org/educacion/web/ensenanzas/atencion-a-la-diversidad/instrucciones/"
PSI = "https://www.gobiernodecanarias.org/boc/2010/181/002.html"
ESO = "https://www.gobiernodecanarias.org/boc/2023/110/001.html"
PROT = "https://www.gobiernodecanarias.org/educacion/web/alumnado-familias/protocolos/formularios_intervencion/index.html"
CATALOG = []
def add(category, kind, url, names):
    for name in names:
        CATALOG.append((category, name, kind, url))
add("EOEP", "Oficial: índice", EOEP, [
    "Anexo I · Coordinación", "Anexo II · Plan de trabajo",
    "Anexo III · Acciones pendientes", "Anexo IV · Censo de informes",
    "Anexo V · Valoración conjunta", "Anexo VI · Eliminación del dictamen",
    "Anexo VII · Evaluación de centros privados y concertados",
    "Anexo VIII · Consentimiento informado",
    "Anexo IX · Nivel competencial y referente curricular"])
add("Atención a la diversidad", "Oficial: índice", DIV, [
    "Anexo 3A · Acuerdo PROMECO", "Anexo 3B · Idoneidad PDC",
    "Anexo 3C · Acuerdo PDC"])
add("Evaluación psicopedagógica", "Regulado", PSI, [
    "Informe psicopedagógico", "Actualización del informe",
    "Preinforme psicopedagógico"])
add("Orientación académica", "Regulado", ESO, [
    "Consejo orientador ESO", "Consejo orientador para Grado Básico"])
add("Bienestar y protección", "Oficial: índice", PROT, [
    "Formularios del protocolo de intervención ante riesgo suicida"])
add("Formación Profesional", "Propuesta interna", "", [
    "Adaptación metodológica", "Adaptación de la evaluación",
    "Necesidades de apoyo durante la FEOE", "Accesibilidad del puesto formativo",
    "Prevención del abandono", "Orientación para la inserción laboral"])
add("Gestión del departamento", "Propuesta interna", "", [
    "Solicitud de intervención", "Registro de entrevista", "Plan de seguimiento",
    "Plan anual de trabajo", "Memoria final"])
def filtered(query, category):
    query = query.casefold().strip()
    return [i for i, item in enumerate(CATALOG)
            if (category == "Todas" or item[0] == category)
            and query in " ".join(item[:3]).casefold()]

def main():
    root = tk.Tk()
    root.title("Orienta360 | Biblioteca documental")
    root.geometry("1000x660")
    root.minsize(720, 500)
    style = ttk.Style(root)
    style.configure("Treeview", rowheight=30)
    header = tk.Frame(root, bg="#24496c", padx=24, pady=18)
    header.pack(fill="x")
    tk.Label(header, text="Orienta360", font=("Segoe UI", 24, "bold"),
             fg="white", bg="#24496c").pack(anchor="w")
    tk.Label(header, text="Biblioteca documental · Canarias · Escritorio 0.1",
             font=("Segoe UI", 11), fg="white", bg="#24496c").pack(anchor="w")
    area = ttk.Frame(root, padding=18)
    area.pack(fill="both", expand=True)
    ttk.Label(area, text="Demostración sin datos personales. Originales pendientes de revisión.",
              wraplength=670).pack(anchor="w", pady=(0, 12))
    filters = ttk.Frame(area)
    filters.pack(fill="x", pady=(0, 10))
    query = tk.StringVar()
    category = tk.StringVar(value="Todas")
    ttk.Label(filters, text="Buscar:").pack(side="left")
    ttk.Entry(filters, textvariable=query).pack(side="left", fill="x", expand=True, padx=8)
    ttk.Combobox(filters, textvariable=category, state="readonly",
                 values=["Todas"] + sorted({item[0] for item in CATALOG}),
                 width=25).pack(side="left")
    tablebox = ttk.Frame(area)
    tablebox.pack(fill="both", expand=True)
    tree = ttk.Treeview(tablebox, columns=("category", "name", "kind"), show="headings", selectmode="browse")
    for col, label, width in [("category", "Ámbito", 205), ("name", "Documento", 390), ("kind", "Tipo", 145)]:
        tree.heading(col, text=label)
        tree.column(col, width=width, minwidth=80)
    scroll = ttk.Scrollbar(tablebox, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)
    info = tk.StringVar()
    ttk.Label(area, textvariable=info, wraplength=670).pack(anchor="w", pady=10)
    bottom = ttk.Frame(area)
    bottom.pack(fill="x")
    def refresh(*_):
        tree.delete(*tree.get_children())
        rows = filtered(query.get(), category.get())
        for i in rows:
            tree.insert("", "end", iid=str(i), values=CATALOG[i][:3])
        info.set(str(len(rows)) + " documentos de referencia. Selecciona uno para consultar su fuente.")
    def details(_=None):
        sel = tree.selection()
        if sel:
            cat, name, kind, url = CATALOG[int(sel[0])]
            info.set(name + " · " + kind + ". " + ("Fuente pública; no equivale a original verificado." if url else "Modelo interno pendiente de diseño y validación."))
    def open_source():
        sel = tree.selection()
        if not sel:
            return
        url = CATALOG[int(sel[0])][3]
        if not url:
            messagebox.showinfo("Modelo interno", "No hay plantilla oficial enlazada.")
        elif messagebox.askyesno("Consulta externa", "Se abrirá la fuente pública en el navegador. ¿Continuar?"):
            webbrowser.open(url)
    ttk.Button(bottom, text="Consultar fuente pública", command=open_source).pack(side="left")
    ttk.Button(bottom, text="Salir", command=root.destroy).pack(side="right")
    query.trace_add("write", refresh)
    category.trace_add("write", refresh)
    tree.bind("<<TreeviewSelect>>", details)
    refresh()
    root.mainloop()

if __name__ == "__main__":
    main()

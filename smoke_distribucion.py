"""Comprobación de distribución; solo crea archivos sintéticos temporales."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import tkinter as tk

def check():
    from secure_demo import create,exclusive,open_checked
    from autenticacion import bootstrap,authenticate,logout
    from permisos import restricted
    from mantenimiento import maintenance
    from informes import render_document
    from vault_demo import run
    from orienta360 import main as desktop
    from academic_demo import open_demo
    import pypdfium2 as pdfium
    from PIL import ImageTk
    secret="Frase de prueba temporal del empaquetado"
    individual="Otra frase individual de prueba temporal"
    cipher=run(secret)
    with TemporaryDirectory(prefix="orienta-smoke-") as tmp:
        path=Path(tmp)/"demo.db"
        backup=Path(tmp)/"backup.db"
        with exclusive(path):
            create(path,secret)
            db=open_checked(path,secret)
            try:
                bootstrap(db,"admin-demo",individual)
                s=authenticate(db,"admin-demo",individual)
                if s is None: raise RuntimeError("Autenticación fallida")
                try:
                    with restricted(db,s):
                        try: db.execute("SELECT * FROM alumnado").fetchall()
                        except Exception: pass
                        else: raise RuntimeError("Permisos administrativos incorrectos")
                finally: logout(db,s)
            finally: db.close()
        maintenance(path,backup,secret,"admin-demo",individual)
        db=open_checked(backup,secret)
        try:
            if db.execute("SELECT cial FROM alumnado").fetchone()[0]!="Z00Z00001Z":
                raise RuntimeError("Copia incorrecta")
        finally: db.close()
        for fmt,signature in (("pdf",b"%PDF"),("docx",b"PK"),("odt",b"PK")):
            data=render_document("DEMO", [("Prueba","Contenido ficticio")],fmt)
            if not data.startswith(signature): raise RuntimeError("Exportación incorrecta: "+fmt)
            if fmt=="pdf":
                doc=pdfium.PdfDocument(data)
                try:
                    page=doc[0]
                    try:
                        bitmap=page.render(scale=1)
                        try: image=bitmap.to_pil().copy()
                        finally: bitmap.close()
                    finally: page.close()
                finally: doc.close()
        root=tk.Tk()
        try:
            root.withdraw()
            photo=ImageTk.PhotoImage(image,master=root)
            if photo.width()<=0: raise RuntimeError("Imagen incorrecta")
            root.update_idletasks()
        finally: root.destroy()
    return {"ok":True,"sqlcipher":cipher,"checks":["cifrado","autenticación","permisos","copia","pdf","docx","odt","pdfium","tk"]}

def main(path):
    # Ruta explícita para la CI, nunca toma datos del usuario.
    try:
        result=check()
    except Exception as exc:
        result={"ok":False,"error":type(exc).__name__}
        # Solo el modo de compilación con datos ficticios registra el traceback.
        import traceback
        result["traceback"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return 0 if result["ok"] else 1

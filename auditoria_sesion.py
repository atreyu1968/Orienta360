"""Auditoría gráfica de expiración con diálogo Tk modal y conexión SQLCipher."""
import tkinter as tk
from permisos import restricted,revoke_desktop
from sesion_segura import SessionGuard
from autenticacion import logout,require

def exercise_idle(db,session):
    root=tk.Tk()
    root.withdraw()
    events=[]
    errors=[]
    root.report_callback_exception=lambda exc,value,tb:errors.append(str(value))
    def query_denied():
        try:db.execute("SELECT count(*) FROM alumnado").fetchone()
        except Exception as exc:
            if "authoriz" not in str(exc).lower() and "autoriz" not in str(exc).lower():
                raise
            events.append("SQL denegado")
        else:raise AssertionError("El acceso SQL continúa disponible.")
    try:
        with restricted(db,session):
            assert db.execute("SELECT count(*) FROM alumnado").fetchone()[0]>=1
            def revoke():
                revoke_desktop(db)
                query_denied()
            guard=SessionGuard(root,0.5,revoke=revoke)
            def modal():
                try:
                    win=tk.Toplevel(root)
                    win.title("Formulario ficticio de prueba")
                    win.grab_set()
                    events.append("Modal abierto")
                    root.wait_window(win)
                except tk.TclError:
                    # La destrucción de la raíz puede interrumpir tkwait.
                    pass
                finally:
                    try:query_denied()
                    except Exception as exc:errors.append(str(exc))
            root.after(30,modal)
            root.mainloop()
            if not guard.timer.closed or not guard.disposed:raise AssertionError("No expiró la sesión.")
            if events!=["Modal abierto","SQL denegado","SQL denegado"]:
                raise AssertionError("Secuencia incorrecta: "+repr(events))
            if errors:raise AssertionError("; ".join(errors))
        logout(db,session)
        try:require(db,session)
        except PermissionError:pass
        else:raise AssertionError("Sesión cerrada aún válida.")
    finally:
        try:root.destroy()
        except tk.TclError:pass
    return "Expiración con modal Tk: revocación SQL previa, consulta pendiente denegada y sesión cerrada"

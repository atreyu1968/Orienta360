"""Control de inactividad local para sesiones gráficas de demostración.
No sustituye al bloqueo de Windows. No considera movimiento de ratón como actividad.
"""
import time
import tkinter as tk

class IdleDeadline:
    def __init__(self,seconds=300,clock=time.monotonic):
        if not isinstance(seconds,(int,float)) or not 0<seconds<=300:
            raise ValueError("Tiempo de inactividad no válido.")
        self.clock=clock
        self.seconds=seconds
        self.deadline=clock()+seconds
        self.closed=False
    def expired(self):
        if self.closed or self.clock()>=self.deadline:
            self.closed=True
        return self.closed
    def touch(self):
        if self.expired():return False
        self.deadline=self.clock()+self.seconds
        return True
    def close(self):
        self.closed=True

class SessionGuard:
    def __init__(self,window,seconds=300,revoke=None,clock=time.monotonic):
        self.window=window
        self.timer=IdleDeadline(seconds,clock)
        self.revoke=revoke
        self.job=None
        self.disposed=False
        self.bindings={}
        for pattern in ("<KeyPress>","<ButtonPress>","<MouseWheel>"):
            self.bindings[pattern]=window.bind_all(pattern,self.activity,add="+")
        window.bind("<Destroy>",self.destroyed,add="+")
        self.job=window.after(250,self.check)
    def destroyed(self,event):
        if event.widget is self.window:self.stop()
    def stop(self):
        self.timer.close()
        if self.job is not None:
            try:self.window.after_cancel(self.job)
            except tk.TclError:pass
            self.job=None
        # bind_all registra los callbacks en la raíz Tcl, no en la ventana modal.
        for pattern,ident in self.bindings.items():
            if ident:
                try:self.window._root()._unbind(("bind","all",pattern),ident)
                except tk.TclError:pass
        self.bindings.clear()
    def close(self):
        if self.disposed:return
        self.disposed=True
        self.stop()
        try:
            if self.revoke:self.revoke()
        finally:
            try:self.window.destroy()
            except tk.TclError:pass
    def activity(self,event=None):
        if not self.timer.touch():
            self.close()
            return "break"
    def check(self):
        self.job=None
        if self.timer.expired():self.close()
        else:self.job=self.window.after(250,self.check)
    def ensure(self):
        if self.timer.expired():
            self.close()
            raise PermissionError("Sesión cerrada por inactividad.")

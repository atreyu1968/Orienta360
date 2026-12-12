"""Configuración LAN local DEMO. No cambia perfiles de red ni direcciones IP."""
import ipaddress
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk,messagebox
from network_policy import parse_policy,load_policy

def powershell():
    return str(Path(os.environ["SystemRoot"])/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe")

def interfaces():
    # Comando fijo sin interpolar datos de usuario. Salida JSON UTF-8.
    script="""$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$rows=@(foreach($a in Get-NetIPAddress -AddressFamily IPv4 -AddressState Preferred) {
  $p=@(Get-NetConnectionProfile -InterfaceIndex $a.InterfaceIndex -ErrorAction SilentlyContinue)
  if($p.Count -eq 1 -and $p[0].NetworkCategory -in @('Private','DomainAuthenticated')) {
    [pscustomobject]@{ip=$a.IPAddress; prefix=[int]$a.PrefixLength; name=$a.InterfaceAlias; category=[string]$p[0].NetworkCategory}
  }
})
ConvertTo-Json -InputObject $rows -Compress
"""
    result=subprocess.run([powershell(),"-NoProfile","-NonInteractive","-Command",script],
        capture_output=True,encoding="utf-8",timeout=30,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    rows=[]
    for row in json.loads(result.stdout):
        try:
            net=ipaddress.IPv4Network(f"{row['ip']}/{row['prefix']}",strict=False)
            policy=parse_policy({"version":1,"mode":"lan","bind":row["ip"],"subnet":str(net)})
            rows.append((row["name"],row["category"],policy))
        except (ValueError,TypeError,KeyError):
            continue
    return rows

def activate(policy):
    if not getattr(sys,"frozen",False):
        raise RuntimeError("Usar la herramienta instalada")
    script=Path(sys.executable).parents[2]/"windows"/"enable-lan.ps1"
    if not script.is_file():
        raise FileNotFoundError("Activador no instalado")
    # No terminar abruptamente el proceso mientras modifica servicios.
    result=subprocess.run([powershell(),"-NoProfile","-NonInteractive","-ExecutionPolicy","RemoteSigned",
        "-File",str(script),"-Address",policy.bind,"-Subnet",policy.subnet],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise RuntimeError("Activación no completada")

def open_lan(parent,root):
    win=tk.Toplevel(parent)
    win.title("Orienta360 · Red local DEMO")
    win.geometry("760x440")
    win.minsize(630,400)
    win.transient(parent)
    win.grab_set()
    frame=ttk.Frame(win,padding=18)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Configuración de red local",font=("Segoe UI",18,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Solo datos ficticios. Elija una interfaz institucional autorizada.").pack(anchor="w",pady=8)
    status=tk.StringVar(win)
    address=tk.StringVar(win)
    ttk.Label(frame,textvariable=status,wraplength=650).pack(anchor="w",pady=8)
    choices=ttk.Combobox(frame,state="readonly",width=65)
    choices.pack(fill="x",pady=8)
    ttk.Label(frame,textvariable=address,wraplength=650).pack(anchor="w",pady=8)
    ttk.Label(frame,text="HTTPS 8443 · PostgreSQL solo local · No modifica la IP de Windows").pack(anchor="w")
    progress=ttk.Progressbar(frame,mode="indeterminate")
    progress.pack(fill="x",pady=16)
    rows=[]
    busy=False
    results=queue.Queue()
    def close():
        if not busy:
            win.destroy()
    def select(*_):
        i=choices.current()
        if 0<=i<len(rows):
            p=rows[i][2]
            address.set(f"Dirección: {p.url}     Subred: {p.subnet}")
        else:
            address.set("")
    def refresh():
        nonlocal rows
        apply.configure(state="disabled")
        choices.configure(values=[])
        choices.set("")
        address.set("")
        try:
            policy=load_policy(root/"Runtime"/"network.json")
            status.set("Dirección actual: "+policy.url)
            if (root/"Configuration"/"lan-stage").exists():
                status.set("Existe una activación incompleta. Se requiere revisión administrativa.")
                return
            if policy.bind!="127.0.0.1":
                status.set("LAN ya configurada: "+policy.url+". No se permite sustituirla desde este asistente.")
                return
            rows=interfaces()
            choices.configure(values=[f"{name} · {category} · {p.bind}/{p.subnet.split('/')[1]}" for name,category,p in rows])
            if rows:
                choices.current(0)
                select()
                apply.configure(state="normal")
            else:
                status.set("No hay interfaces privadas o de dominio compatibles.")
        except Exception:
            status.set("No se pudo consultar la configuración de red.")
    def start():
        nonlocal busy
        if busy or choices.current()<0:
            return
        p=rows[choices.current()][2]
        if not messagebox.askyesno("Confirmar activación",f"Autoriza la red {p.subnet} para {p.url}? Se interrumpirá temporalmente el servicio central.",parent=win):
            return
        busy=True
        for b in (apply,reload,exit_button):
            b.configure(state="disabled")
        choices.configure(state="disabled")
        progress.start(10)
        status.set("Aplicando configuración y comprobando conexión autenticada…")
        def worker():
            try:
                activate(p)
                results.put(True)
            except Exception:
                results.put(False)
        def poll():
            nonlocal busy
            try:
                success=results.get_nowait()
            except queue.Empty:
                win.after(200,poll)
                return
            busy=False
            progress.stop()
            reload.configure(state="normal")
            exit_button.configure(state="normal")
            choices.configure(state="readonly")
            refresh()
            if success:
                messagebox.showinfo("Orienta360","Activación completada. Compruebe un terminal autorizado independiente.",parent=win)
            else:
                messagebox.showerror("Orienta360","Activación no completada. Revise el estado antes de repetirla.",parent=win)
        threading.Thread(target=worker,daemon=False).start()
        win.after(200,poll)
    bar=ttk.Frame(frame)
    bar.pack(fill="x")
    apply=ttk.Button(bar,text="Activar LAN",state="disabled",command=start)
    apply.pack(side="left",padx=4)
    reload=ttk.Button(bar,text="Detectar interfaces",command=refresh)
    reload.pack(side="left",padx=4)
    exit_button=ttk.Button(bar,text="Cerrar",command=close)
    exit_button.pack(side="right")
    choices.bind("<<ComboboxSelected>>",select)
    win.protocol("WM_DELETE_WINDOW",close)
    refresh()

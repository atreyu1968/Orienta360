"""Impresión DEMO mediante GDI. Windows puede conservar datos en su spooler."""
import os

def fit_rect(image_size,printable_size):
    w,h=image_size
    pw,ph=printable_size
    if min(w,h,pw,ph)<=0:
        raise ValueError("Dimensiones inválidas")
    scale=min(pw/w,ph/h)
    width,height=max(1,int(w*scale)),max(1,int(h*scale))
    x,y=(pw-width)//2,(ph-height)//2
    return (x,y,x+width,y+height)

def local_printers():
    if os.name!="nt":
        return ()
    import win32print
    rows=win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL,None,2)
    result=[]
    for row in rows:
        # No seleccionar automáticamente impresoras remotas o compartidas.
        if row["Attributes"] & (win32print.PRINTER_ATTRIBUTE_NETWORK|win32print.PRINTER_ATTRIBUTE_SHARED):
            continue
        port=row["pPortName"].upper()
        if port in ("FILE:","PORTPROMPT:","NUL:") or port.startswith("\\\\"):
            continue
        result.append(row["pPrinterName"])
    return tuple(sorted(set(result),key=str.casefold))

def print_pdf(data,printer):
    """Una copia, todas las páginas. Resultado significa envío a cola, no impresión física."""
    if os.name!="nt" or printer not in local_printers():
        raise ValueError("Impresora local no disponible")
    import win32ui
    import win32con
    from PIL import ImageWin
    from pdf_memory import MemoryPDF
    dc=win32ui.CreateDC()
    started=False
    try:
        dc.CreatePrinterDC(printer)
        width=dc.GetDeviceCaps(win32con.HORZRES)
        height=dc.GetDeviceCaps(win32con.VERTRES)
        if min(width,height)<=0:
            raise ValueError("Área imprimible no disponible")
        with MemoryPDF(data) as document:
            job=dc.StartDoc("Orienta360 DEMO")
            if job<=0:
                raise RuntimeError("No se pudo iniciar el trabajo")
            started=True
            for index in range(document.count):
                image=document.image(index,3)
                try:
                    dc.StartPage()
                    dib=ImageWin.Dib(image)
                    dib.draw(dc.GetHandleOutput(),fit_rect(image.size,(width,height)))
                    dc.EndPage()
                finally:
                    image.close()
            dc.EndDoc()
            started=False
            return {"paginas":document.count}
    finally:
        if started:
            try:
                dc.AbortDoc()
            except Exception:
                pass
        dc.DeleteDC()

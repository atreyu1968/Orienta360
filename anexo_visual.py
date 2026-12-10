"""Prueba visual del anexo 3B (2026-27), NO documento oficial ni firma.
El original se conserva intacto. Salida nueva, sin objetos ni certificación del PDF fuente.
"""
from io import BytesIO
from hashlib import sha256
from pathlib import Path
from originales import versions
from configuracion import COMPETENCIAS
CODE="AUX-DIV-3B"
# Coordenadas proporcionales a la captura pública cotejada de 1024 x 1449.
# Recorte: excluye escudo/folio superior y bloque de firma y verificación inferior.
W,H=1024,1449
CROP=(200,250,915,1080)
# Huella del original público 2026-27 descargado en la ejecución 48674859806.
# Los cambios de plantilla requieren una nueva comprobación de coordenadas.
APPROVED_SOURCE_SHA256="cae63d6b961b65a073b5ac796a286d0ceb4577d5f2512e0429496d1e22b96ae4"
def load_original(root):
    copies=versions(root,"DIV-3B")
    if not copies:
        raise ValueError("Descargue primero el anexo 3B desde Originales oficiales.")
    meta,path=copies[0]
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=meta["sha256"]:
        raise ValueError("Original alterado.")
    if meta["sha256"]!=APPROVED_SOURCE_SHA256:
        raise ValueError("Versión del original no cotejada. Requiere revisión de coordenadas antes de exportar.")
    return data,meta["sha256"]
def values(report):
    if report["codigo"]!=CODE or report["estado"]!="revisado":
        raise ValueError("Seleccione una ficha auxiliar 3B revisada.")
    p=report["contenido"]
    if p["curso"]!="2026-2027" or not str(p["cial"]).startswith("Z00Z") or not p["nombre"].startswith("FICTICIO") or p["apellidos"]!="PRUEBA":
        raise ValueError("Solo se admiten registros sintéticos del curso 2026-2027.")
    f=p["campos"]
    if not f["Tutor/a (ficticio)"].startswith("FICTICIO "):
        raise ValueError("Tutor de prueba requerido.")
    if any(f[k] not in ("PA","AD","MA","EX") for k in COMPETENCIAS):
        raise ValueError("Valoraciones incompletas.")
    decision=f["Año de PDC determinado por equipo docente"]
    if decision not in ("Primer año","Segundo año"):
        raise ValueError("Seleccione una decisión de ejemplo.")
    return p,f,decision
def render(data,digest,report):
    if sha256(data).hexdigest()!=digest or len(data)>30*1024*1024:
        raise ValueError("Integridad incorrecta.")
    p,f,decision=values(report)
    import pypdfium2 as pdfium
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth
    doc=pdfium.PdfDocument(data)
    try:
        if len(doc)!=1: raise ValueError("La plantilla ya no tiene una página.")
        page=doc[0]
        try:
            w,h=page.get_size()
            if abs(w/h-W/H)>.006 or page.get_rotation()!=0:
                raise ValueError("Geometría de plantilla incompatible.")
            textpage=page.get_textpage()
            try:
                raw=" ".join(textpage.get_text_range().upper().split())
            finally: textpage.close()
            for anchor in ("ANEXO 3B","2026-2027","IDONEIDAD","CCL","CPSAA","CCEC","PRIMER AÑO","SEGUNDO AÑO"):
                if anchor not in raw: raise ValueError("Plantilla no reconocida: "+anchor)
            bitmap=page.render(scale=3)
            try:
                im=bitmap.to_pil().convert("RGB")
                iw,ih=im.size
                region=im.crop(tuple(round(v*(iw/W if i%2==0 else ih/H)) for i,v in enumerate(CROP)))
            finally: bitmap.close()
        finally: page.close()
    finally: doc.close()
    out=BytesIO()
    pw,ph=A4
    c=canvas.Canvas(out,pagesize=A4)
    c.setTitle("DEMO - Prueba visual anexo 3B - sin validez administrativa")
    sx,sy=pw/W,ph/H
    def xy(x,y): return x*sx,ph-y*sy
    x1,y1,x2,y2=CROP
    c.drawImage(ImageReader(region),x1*sx,ph-y2*sy,width=(x2-x1)*sx,height=(y2-y1)*sy)
    c.setFillColorRGB(.65,.12,.12)
    c.setFont("Helvetica-Bold",15)
    c.drawCentredString(pw/2,ph-40,"DEMONSTRACIÓN - SIN VALIDEZ")
    c.setFont("Helvetica",9)
    c.drawCentredString(pw/2,ph-55,"Datos ficticios. Copia visual sin firma ni verificación oficial.")
    c.setFillColorRGB(0,.15,.4)
    def fill(x,y,limit,text,size=8):
        text=str(text)
        if any(ord(ch)<32 for ch in text) or len(text)>160:
            raise ValueError("Campo incompatible con la plantilla.")
        # Evitar caracteres que la fuente estándar no representa.
        try: text.encode("cp1252")
        except UnicodeEncodeError: raise ValueError("Caracteres no representables en la plantilla.") from None
        while size>6 and stringWidth(text,"Helvetica-Bold",size)>limit*sx: size-=.25
        if stringWidth(text,"Helvetica-Bold",size)>limit*sx: raise ValueError("Campo demasiado largo; revise el borrador.")
        c.setFillColorRGB(1,1,1)
        c.rect(x*sx,ph-(y+2)*sy,limit*sx,12*sy,stroke=0,fill=1)
        c.setFillColorRGB(0,.15,.4)
        c.setFont("Helvetica-Bold",size)
        c.drawString(*xy(x,y),text)
    fill(282,333,274,f["Tutor/a (ficticio)"],7)
    fill(254,348,273,p["nombre"]+" "+p["apellidos"],7)
    fill(588,348,35,p["grupo"],7)
    fill(647,348,49,str(p["nivel"])+".º",7)
    fill(346,362,69,"2026-2027",6)
    for k,x in zip(COMPETENCIAS,(243,322,406,488,579,674,764,855)):
        c.setFont("Helvetica-Bold",9)
        c.drawCentredString(*xy(x,508),f[k])
    # Casilla de seis píxeles de ancho en la captura de referencia.
    # Cuadrado interior, sin tocar el texto ni modificar la otra opción.
    x,y=xy(217,616 if decision=="Primer año" else 646)
    c.setFillColorRGB(0,.15,.4)
    c.rect(x-1.6*sx,y-1.6*sy,3.2*sx,3.2*sy,stroke=0,fill=1)
    c.setFillColorRGB(.65,.12,.12)
    c.setFont("Helvetica-Bold",10)
    c.drawCentredString(pw/2,ph-690,"COPIA DE TRABAJO - NO FIRMAR NI TRAMITAR")
    c.setFont("Helvetica",8)
    c.drawCentredString(pw/2,ph-704,"Original público intacto. Identificador SHA-256 de la fuente:")
    c.setFont("Courier",7)
    c.drawCentredString(pw/2,ph-716,digest)
    c.showPage()
    c.save()
    return out.getvalue()

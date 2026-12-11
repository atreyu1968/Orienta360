"""Piloto visual 3A/3C, únicamente para datos sintéticos.
Habilitado solo para las huellas cotejadas y copias ficticias revisadas.
"""
from io import BytesIO
from hashlib import sha256
from pathlib import Path
from originales import versions
from formularios_aux import COMMON,validate

W,H=1024,1449
# Cuerpo visible en las páginas públicas cotejadas el 11/12/2026.
# Se excluyen escudo, folio y certificación electrónica; firmas quedan vacías.
CROP=(198,220,886,1092)
MODELS={
 "DIV-3A":{"anchors":("ANEXO 3A","2026-2027","MEJORA DE LA CONVIVENCIA","EXPONEN","ACUERDAN"),
 "boxes":{"director":(237,328,419),"centro1":(238,343,260),"representante":(237,373,430),"dni":(773,373,105),
 "alumno":(527,388,350),"nivel":(425,403,48),"centro2":(552,403,178),"domicilio":(325,418,552),"lugar":(255,705,226)}},
 "DIV-3C":{"anchors":("ANEXO 3C","2026-2027","DIVERSIFICACIÓN CURRICULAR","EXPONEN","ACUERDAN"),
 "boxes":{"director":(257,328,344),"centro1":(239,343,419),"representante":(245,373,381),"dni":(698,373,137),
 "alumno":(248,403,446),"nivel":(236,418,62),"centro2":(367,418,227),"lugar":(358,705,156)},
 "choices":{"Primer año":(678,534),"Segundo año":(785,534)}}
}
# Huellas de los originales de la ejecución 48746757607; tres ejemplos inspeccionados.
# No acredita validez administrativa; mantener revisión visual por cada exportación.
APPROVED={
 "DIV-3A":"3a39cd80257872b403c14789fa8ee19718a42b84d43677a95b855a9b3bed4fc1",
 "DIV-3C":"c4b38e355ade1fe446e2dfb2975993b6542be173d8b682a4c382a2451bf88a32"
}
def load_original(root,code):
    if code not in MODELS or code not in APPROVED:
        raise ValueError("Original pendiente de cotejo visual y aprobación de huella.")
    for meta,path in versions(root,code):
        if meta["sha256"]==APPROVED[code]:
            data=Path(path).read_bytes()
            if sha256(data).hexdigest()==APPROVED[code]:return data,APPROVED[code]
    raise ValueError("Descargue el original público cotejado.")
def values(report):
    code=report.get("codigo","").removeprefix("AUX-")
    if code not in MODELS or report.get("estado")!="revisado":raise ValueError("Seleccione ficha auxiliar 3A o 3C revisada.")
    p=report["contenido"]
    if p["curso"]!="2026-2027" or not p["cial"].startswith("Z00Z") or not p["nombre"].startswith("FICTICIO ") or p["apellidos"]!="PRUEBA":
        raise ValueError("Solo expediente sintético del curso 2026-2027.")
    f=p["campos"]
    expected=set(COMMON)|({"Año de PDC acordado"} if code=="DIV-3C" else set())
    if set(f)!=expected:raise ValueError("Campos de ficha incompatibles.")
    validate(report["codigo"],f,True)
    centre=p["centro"]["denominacion"]
    if not centre.startswith("IES FICTICIO") and not centre.startswith("CENTRO FICTICIO"):
        raise ValueError("Centro ficticio requerido.")
    if not f["Domicilio de notificación ficticio"].startswith("DEMO-") or not f["Lugar de firma previsto"].startswith("DEMO-"):
        raise ValueError("Domicilio y lugar deben comenzar por DEMO-.")
    if type(p["nivel"]) is not int or p["nivel"] not in (1,2,3,4):
        raise ValueError("Nivel ESO no válido.")
    return code,{"director":f["Director/a (ficticio)"],"centro1":centre,"representante":f["Representante legal (ficticio)"],"dni":f["DNI de prueba"],
       "alumno":p["nombre"]+" "+p["apellidos"],"nivel":str(p["nivel"])+".º","centro2":centre,"domicilio":f["Domicilio de notificación ficticio"],"lugar":f["Lugar de firma previsto"]},f.get("Año de PDC acordado")
def render(data,digest,report,*,audit=False):
    code,fields,choice=values(report)
    if sha256(data).hexdigest()!=digest or len(data)>30*1024*1024:
        raise ValueError("Integridad incorrecta.")
    if not audit and APPROVED.get(code)!=digest:raise ValueError("Original no aprobado.")
    import pypdfium2 as pdfium
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth
    spec=MODELS[code]
    doc=pdfium.PdfDocument(data)
    try:
        if len(doc)!=1:raise ValueError("Se requiere original de una página.")
        page=doc[0]
        try:
            w,h=page.get_size()
            if page.get_rotation()!=0 or abs(w/h-W/H)>.006:raise ValueError("Geometría incompatible.")
            tp=page.get_textpage()
            try:raw=" ".join(tp.get_text_range().upper().split())
            finally:tp.close()
            if any(a not in raw for a in spec["anchors"]):raise ValueError("Original incompatible.")
            bmp=page.render(scale=3)
            try:
                im=bmp.to_pil().convert("RGB")
                region=im.crop(tuple(round(v*(im.width/W if i%2==0 else im.height/H)) for i,v in enumerate(CROP)))
            finally:bmp.close()
        finally:page.close()
    finally:doc.close()
    out=BytesIO();pw,ph=A4
    sx,sy=pw/W,ph/H
    c=canvas.Canvas(out,pagesize=A4)
    c.setTitle("DEMO - "+code+" - sin validez administrativa")
    x1,y1,x2,y2=CROP
    c.drawImage(ImageReader(region),x1*sx,ph-y2*sy,width=(x2-x1)*sx,height=(y2-y1)*sy)
    c.setFillColorRGB(.65,.12,.12);c.setFont("Helvetica-Bold",15)
    c.drawCentredString(pw/2,ph-40,"DEMONSTRACIÓN - SIN VALIDEZ")
    c.setFont("Helvetica",9);c.drawCentredString(pw/2,ph-55,"Copia ficticia de trabajo. No acredita acuerdos ni consentimiento.")
    def fill(box,value,paint=True):
        x,y,width=box
        if not value or len(value)>160 or any(ord(v)<32 for v in value):raise ValueError("Campo incompatible.")
        try:value.encode("cp1252")
        except UnicodeEncodeError:raise ValueError("Caracteres no representables.") from None
        size=7.5
        while size>6 and stringWidth(value,"Helvetica-Bold",size)>width*sx:size-=.25
        if stringWidth(value,"Helvetica-Bold",size)>width*sx:raise ValueError("Campo demasiado largo.")
        if paint:
            c.setFillColorRGB(1,1,1);c.rect(x*sx,ph-(y+2)*sy,width*sx,10*sy,stroke=0,fill=1)
        c.setFillColorRGB(0,.15,.4);c.setFont("Helvetica-Bold",size)
        c.drawString(x*sx,ph-y*sy,value)
    for k,box in spec["boxes"].items():fill(box,fields[k])
    if code=="DIV-3C":
        x,y=spec["choices"][choice]
        c.setFillColorRGB(0,.15,.4);c.rect((x-2.5)*sx,ph-(y+2.5)*sy,5*sx,5*sy,stroke=0,fill=1)
        # No existe una línea inequívoca para domicilio en 3C. Nota fuera del cuerpo.
        c.setFillColorRGB(.65,.12,.12);c.setFont("Helvetica",8)
        c.drawString(116,ph-657,"Dato auxiliar DEMO, pendiente de verificar ubicación del domicilio:")
        fill((200,1150,680),fields["domicilio"],False)
    c.setFillColorRGB(.65,.12,.12);c.setFont("Helvetica-Bold",10)
    c.drawCentredString(pw/2,ph-690,"COPIA DE TRABAJO - NO FIRMAR NI TRAMITAR")
    c.setFont("Helvetica",8);c.drawCentredString(pw/2,ph-704,"Original público intacto. Identificador SHA-256 de la fuente:")
    c.setFont("Courier",7);c.drawCentredString(pw/2,ph-716,digest)
    c.showPage();c.save()
    return out.getvalue()

"""Consentimiento informado: copia de trabajo sintética, SIN opciones marcadas."""
from hashlib import sha256
from io import BytesIO
from originales import versions
from formularios_aux import MODELS,validate
CODE="EOEP-VIII"
SOURCE_SHA="3433a3deda664e6bca27a0ae97953efa7c8296891a70d52acd5bca30e10a3e81"
# Coordenadas de la imagen de referencia 893 x 1263, folio 42/51.
W,H=893,1263
CROP=(150,220,810,852)
BOXES={"representante1":(197,288,367),"dni1":(635,288,165),
       "representante2":(421,310,334),"dni2":(208,332,135),
       "alumno":(159,355,497),"centro":(393,377,400),
       "lugar":(236,623,232)}
def load_original(root):
    for meta,path in versions(root,CODE):
        if meta["sha256"]==SOURCE_SHA:
            data=path.read_bytes()
            if sha256(data).hexdigest()==SOURCE_SHA:return data,SOURCE_SHA
    raise ValueError("Descargue el original público cotejado del anexo VIII.")
def values(report):
    if report.get("codigo")!="AUX-EOEP-VIII" or report.get("estado")!="revisado":
        raise ValueError("Seleccione ficha auxiliar de consentimiento revisada.")
    p=report["contenido"]
    if p["curso"]!="2026-2027" or not p["cial"].startswith("Z00Z") or not p["nombre"].startswith("FICTICIO ") or p["apellidos"]!="PRUEBA":
        raise ValueError("Solo expediente sintético de 2026-2027.")
    f=p["campos"]
    if set(f)!=set(MODELS["AUX-EOEP-VIII"][1]):raise ValueError("Campos no compatibles.")
    validate("AUX-EOEP-VIII",f,True)
    centre=p["centro"]["denominacion"]
    if not centre.startswith(("IES FICTICIO","CENTRO FICTICIO")) or not f["Lugar de firma previsto"].startswith("DEMO-"):
        raise ValueError("Centro y lugar ficticios requeridos.")
    # La opción comunicada NO se devuelve al motor visual ni se usa para marcar casillas.
    return {"representante1":f["Responsable legal 1 (ficticio)"],"dni1":f["DNI de prueba 1"],
            "representante2":f["Responsable legal 2 (ficticio)"],"dni2":f["DNI de prueba 2"],
            "alumno":p["nombre"]+" "+p["apellidos"],"centro":centre,"lugar":f["Lugar de firma previsto"]}
def render(data,digest,report,*,audit=False):
    fields=values(report)
    if sha256(data).hexdigest()!=digest or len(data)>30*1024*1024 or (not audit and digest!=SOURCE_SHA):
        raise ValueError("Original no cotejado o integridad incorrecta.")
    import pypdfium2 as pdfium
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth
    doc=pdfium.PdfDocument(data)
    try:
        if len(doc)!=1:raise ValueError("Se requiere original de una página.")
        page=doc[0]
        try:
            w,h=page.get_size()
            if page.get_rotation()!=0 or abs(w/h-W/H)>.004:raise ValueError("Geometría incompatible.")
            tp=page.get_textpage()
            try:raw=" ".join(tp.get_text_range().upper().split())
            finally:tp.close()
            if any(a not in raw for a in ("ANEXO VIII","CONSENTIMIENTO INFORMADO","NO CONSIENTE","REGISTRO DE ENTRADA")):
                raise ValueError("Original incompatible.")
            bmp=page.render(scale=3)
            try:
                im=bmp.to_pil().convert("RGB")
                region=im.crop(tuple(round(v*(im.width/W if i%2==0 else im.height/H)) for i,v in enumerate(CROP)))
            finally:bmp.close()
        finally:page.close()
    finally:doc.close()
    out=BytesIO();pw,ph=A4
    sx,sy=pw/W,ph/H
    c=canvas.Canvas(out,pagesize=A4,invariant=1)
    c.setTitle("DEMO - Anexo VIII - sin validez administrativa")
    x1,y1,x2,y2=CROP
    c.drawImage(ImageReader(region),x1*sx,ph-y2*sy,width=(x2-x1)*sx,height=(y2-y1)*sy)
    c.setFillColorRGB(.65,.12,.12);c.setFont("Helvetica-Bold",15)
    c.drawCentredString(pw/2,ph-40,"DEMONSTRACIÓN - SIN VALIDEZ")
    c.setFont("Helvetica",10);c.drawCentredString(pw/2,ph-57,"Preparación de datos ficticios. Ambas casillas permanecen en blanco.")
    for key,value in fields.items():
        if not value:continue
        x,y,width=BOXES[key]
        if len(value)>160 or any(ord(v)<32 for v in value):raise ValueError("Campo incompatible.")
        try:value.encode("cp1252")
        except UnicodeEncodeError:raise ValueError("Caracteres no representables.") from None
        size=8.5
        while size>6 and stringWidth(value,"Helvetica-Bold",size)>width*sx:size-=.25
        if stringWidth(value,"Helvetica-Bold",size)>width*sx:raise ValueError("Campo demasiado largo.")
        c.setFillColorRGB(1,1,1);c.rect(x*sx,ph-(y+2)*sy,width*sx,13*sy,stroke=0,fill=1)
        c.setFillColorRGB(0,.15,.4);c.setFont("Helvetica-Bold",size)
        c.drawString(x*sx,ph-y*sy,value)
    c.setFillColorRGB(.65,.12,.12);c.setFont("Helvetica-Bold",10)
    c.drawCentredString(pw/2,ph-610,"COPIA DE TRABAJO - NO FIRMAR NI TRAMITAR")
    c.setFont("Helvetica",9);c.drawCentredString(pw/2,ph-625,"No acredita consentimiento, firma ni registro de entrada.")
    c.setFont("Helvetica",8);c.drawCentredString(pw/2,ph-642,"SHA-256 del original público intacto:")
    c.setFont("Courier",7);c.drawCentredString(pw/2,ph-654,digest)
    c.showPage();c.save()
    return out.getvalue()

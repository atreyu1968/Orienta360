"""Imágenes institucionales locales. No descargar ni utilizar rutas remotas."""
import base64
import hashlib
from io import BytesIO
from PIL import Image,ImageOps

MAX_SOURCE=4*1024*1024
MAX_LOGO=65536
SIZE=(480,160)
SLOTS=("gobierno","centro")

def normalize(raw):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_SOURCE:
        raise ValueError("Imagen demasiado grande")
    with Image.open(BytesIO(raw),formats=("PNG","JPEG")) as img:
        if img.width*img.height>8_000_000 or getattr(img,"n_frames",1)!=1:
            raise ValueError("Dimensiones o formato no admitidos")
        img=ImageOps.exif_transpose(img).convert("RGBA")
        img.thumbnail(SIZE,Image.Resampling.LANCZOS)
        canvas=Image.new("RGB",SIZE,"white")
        canvas.paste(img,((SIZE[0]-img.width)//2,(SIZE[1]-img.height)//2),img)
        for colors in (256,128,64,32):
            out=BytesIO()
            canvas.quantize(colors=colors).save(out,format="PNG",optimize=True)
            data=out.getvalue()
            if len(data)<=MAX_LOGO:
                return data
    raise ValueError("No se pudo reducir el logotipo")

def checked_png(data):
    if not isinstance(data,bytes) or not 0<len(data)<=MAX_LOGO:
        raise ValueError("Tamaño de logotipo no admitido")
    with Image.open(BytesIO(data),formats=("PNG",)) as img:
        if img.size!=SIZE or getattr(img,"n_frames",1)!=1:
            raise ValueError("Logotipo no normalizado")
        img.verify()
    return data

def historical_logos(context):
    """No sustituir logos antiguos por los vigentes ni aceptar URL."""
    result={}
    for slot in SLOTS:
        encoded=context.get("logo_"+slot)
        digest=context.get("logo_"+slot+"_sha256")
        if encoded is None and digest is None:
            continue
        if not isinstance(encoded,str) or len(encoded)>90000 or not isinstance(digest,str):
            raise ValueError("Logotipo histórico incorrecto")
        data=base64.b64decode(encoded,validate=True)
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError("Huella del logotipo incompatible")
        result[slot]=checked_png(data)
    return result

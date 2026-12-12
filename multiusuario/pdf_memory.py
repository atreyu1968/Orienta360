"""Visor de PDF generados por Orienta360. No abre documentos externos."""
import pypdfium2 as pdfium

MAX_BYTES=16*1024*1024
MAX_PAGES=100

class MemoryPDF:
    def __init__(self,data):
        if not isinstance(data,bytes) or not data.startswith(b"%PDF-") or len(data)>MAX_BYTES:
            raise ValueError("PDF no admitido")
        self.doc=pdfium.PdfDocument(data)
        try:
            self.count=len(self.doc)
            if not 1<=self.count<=MAX_PAGES:
                raise ValueError("Número de páginas no admitido")
        except Exception:
            self.close()
            raise
    def close(self):
        if self.doc is not None:
            self.doc.close()
            self.doc=None
    def __enter__(self):
        return self
    def __exit__(self,*_):
        self.close()
    def image(self,index,scale=1.0):
        if self.doc is None or type(index) is not int or not 0<=index<self.count or not 0.5<=scale<=3:
            raise ValueError("Página o escala no admitida")
        page=self.doc[index]
        try:
            width,height=page.get_size()
            if width<=0 or height<=0 or width*height*scale*scale>12_000_000 or max(width,height)*scale>6000:
                raise ValueError("Página demasiado grande")
            bitmap=page.render(scale=scale)
            try:
                # Copia independiente de la memoria nativa de PDFium.
                return bitmap.to_pil().convert("RGB").copy()
            finally:
                bitmap.close()
        finally:
            page.close()

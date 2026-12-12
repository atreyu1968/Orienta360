# Motor ODT original (b62f7f2567265212bbb81136be569fb20f1b0229).
"""Exportación ODT nativa en memoria (OpenDocument 1.2). Sin LibreOffice instalado."""
from io import BytesIO
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
from xml.sax.saxutils import escape

MIME="application/vnd.oasis.opendocument.text"
NS='xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" xmlns:xlink="http://www.w3.org/1999/xlink"'
XML='<?xml version="1.0" encoding="UTF-8"?>'

def paragraph(text):
    return '<text:p text:style-name="Body">'+escape(text)+'</text:p>'

def make_odt(title,warning,sections,logos=None):
    logos=logos or {}
    pictures={slot:logos[slot] for slot in ("gobierno","centro") if slot in logos}
    frames=[]
    for slot in pictures:
        frames.append(f'<draw:frame draw:name="{slot}" text:anchor-type="as-char" svg:width="3.8cm" svg:height="1.2667cm"><draw:image xlink:href="Pictures/{slot}.png" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/></draw:frame>')
    logo_header='<text:p>'+('<text:s text:c="8"/>'.join(frames))+'</text:p>' if frames else ""
    picture_manifest="".join(f'<manifest:file-entry manifest:full-path="Pictures/{slot}.png" manifest:media-type="image/png"/>' for slot in pictures)
    parts=[paragraph(warning),'<text:h text:style-name="Title" text:outline-level="1">'+escape(title)+'</text:h>']
    for label,value in sections:
        parts.append('<text:h text:style-name="Heading" text:outline-level="2">'+escape(label)+'</text:h>')
        parts.extend(paragraph(line) for line in value.split("\n"))
    content=XML+f'<office:document-content {NS} office:version="1.2"><office:body><office:text>'+''.join(parts)+'</office:text></office:body></office:document-content>'
    styles=XML+f"""<office:document-styles {NS} office:version="1.2">
    <office:styles>
    <style:default-style style:family="paragraph"><style:text-properties fo:font-family="Arial" fo:font-size="11pt" fo:color="#172033"/></style:default-style>
    <style:style style:name="Body" style:family="paragraph"><style:paragraph-properties fo:margin-bottom="0.18cm"/></style:style>
    <style:style style:name="Title" style:family="paragraph"><style:paragraph-properties fo:margin-top="0.4cm" fo:margin-bottom="0.5cm"/><style:text-properties fo:font-size="20pt" fo:font-weight="bold" fo:color="#24496c"/></style:style>
    <style:style style:name="Heading" style:family="paragraph"><style:paragraph-properties fo:margin-top="0.35cm" fo:margin-bottom="0.15cm" fo:keep-with-next="always"/><style:text-properties fo:font-size="13pt" fo:font-weight="bold" fo:color="#24496c"/></style:style>
    </office:styles>
    <office:automatic-styles><style:page-layout style:name="A4"><style:page-layout-properties fo:page-width="21cm" fo:page-height="29.7cm" fo:margin="2cm" style:print-orientation="portrait"/><style:header-style><style:header-footer-properties fo:min-height="0.5cm" fo:margin-bottom="0.3cm"/></style:header-style><style:footer-style><style:header-footer-properties fo:min-height="0.5cm" fo:margin-top="0.3cm"/></style:footer-style></style:page-layout></office:automatic-styles>
    <office:master-styles><style:master-page style:name="Standard" style:page-layout-name="A4"><style:header>{logo_header}<text:p>Orienta360 · Departamento de Orientación</text:p></style:header><style:footer><text:p>Orienta360 | DEMOSTRACIÓN · NO OFICIAL · Página <text:page-number text:select-page="current">1</text:page-number></text:p></style:footer></style:master-page></office:master-styles>
    </office:document-styles>"""
    manifest=XML+f"""<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
    <manifest:file-entry manifest:full-path="/" manifest:media-type="{MIME}" manifest:version="1.2"/>
    <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
    <manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>
    {picture_manifest}</manifest:manifest>"""
    out=BytesIO()
    with ZipFile(out,"w",compression=ZIP_DEFLATED) as z:
        z.writestr("mimetype",MIME,compress_type=ZIP_STORED)
        z.writestr("content.xml",content.encode("utf-8"))
        z.writestr("styles.xml",styles.encode("utf-8"))
        for slot,data in pictures.items():
            z.writestr(f"Pictures/{slot}.png",data)
        z.writestr("META-INF/manifest.xml",manifest.encode("utf-8"))
    return out.getvalue()

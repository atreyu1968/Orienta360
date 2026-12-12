"""Exportación local DEMO; nunca sustituye un original oficial."""
from pathlib import Path
from structured_reports import BY_TITLE,TEMPLATES,validate_payload,AUX_TEMPLATES
from aux_documents import metadata
from document_renderer import render_document
from branding import historical_logos

FORMATS=("pdf","docx","odt")

def sections(report):
    if report["estado"]!="revisado":
        raise ValueError("Solo informes revisados")
    title=report["titulo"]
    content=report["contenido"]
    validate_payload(title,content,complete=True)
    context=report.get("contexto")
    if context is None:
        raise ValueError("No consta identificación histórica; exportación bloqueada")
    rows=[
        ("Identificación documental",f"Informe {report['id']} · Revisión {report['revision']} · Revisado"),
        ("Centro educativo",f"{context.get('centro') or 'No registrado'} · {context.get('centro_codigo') or 'Sin código'}\nMunicipio: {context.get('municipio') or 'No registrado'} · EOEP: {context.get('eoep') or 'No registrado'}"),
        ("Alumnado",f"{context['nombre']} {context['apellidos']}\nCIAL: {context['cial'] or 'No registrado'}"),
        ("Matrícula",f"{context['curso_inicio']}/{context['curso_fin']} · {context['ensenanza']} · {context['nivel']} · Grupo {context['grupo']}"),
        ("Profesional",f"{context.get('profesional_nombre') or context['autor']} · {context.get('profesional_cargo') or 'Cargo no registrado'}"),
        ("Fecha de creación",context["capturado"]),
    ]
    if context.get("informe_previo"):
        p=context["informe_previo"]
        rows.append(("Informe previo",f"Informe {p['id']} · Revisión {p['revision']} · {p['titulo']}"))
    code=BY_TITLE.get(title)
    if code in AUX_TEMPLATES:
        m=metadata(code)
        rows.append(("Referencia auxiliar no oficial",f"{m['anexo']}\n{m['url']}\n{m['estado']}"))
    if code:
        rows.extend((key,content["campos"][key] or "No consignado") for key in TEMPLATES[code][1])
    else:
        rows.append(("Contenido de prueba",content["demo"]))
    return rows

def preview(report):
    return "DEMOSTRACIÓN · NO OFICIAL · DATOS FICTICIOS\n\n"+report["titulo"]+"\n\n"+"\n\n".join(f"{key}\n{value}" for key,value in sections(report))

def document_bytes(report,fmt):
    if fmt not in FORMATS:
        raise ValueError("Formato no permitido")
    rows=sections(report)
    logos=historical_logos(report["contexto"])
    data=render_document(report["titulo"],rows,fmt,logos)
    if not data or len(data)>16*1024*1024:
        raise ValueError("Documento fuera de tamaño permitido")
    return data

def export_file(report,fmt,destination):
    if fmt not in FORMATS:
        raise ValueError("Formato no permitido")
    path=Path(destination)
    if path.suffix.lower()!="."+fmt:
        raise ValueError("Extensión no compatible")
    data=document_bytes(report,fmt)
    # Generar en memoria y abrir en modo exclusivo: nunca sobrescribir.
    with path.open("xb") as stream:
        stream.write(data)
    return len(data)

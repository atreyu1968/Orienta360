"""Planificación y composición por lotes de borradores. Exclusivamente local.
No guarda, revisa, exporta ni reemplaza contenido existente.
"""
from redaccion_local import eligible,permitted,draft,compose,fingerprint,STYLES
def allowed(field,report=None):
    return eligible(report["codigo"],field) if report is not None else permitted(field)
def status(values,editable,report=None,prepared=None):
    prepared=prepared or {}
    return {k:("Con contenido" if v.strip() else
                "Manual" if k not in editable or not allowed(k,report) else
                "Preparado" if k in prepared else "Pendiente")
            for k,v in values.items()}
def build(values,editable,plans,db=None,aid=None,report=None):
    """Genera exclusivamente campos vacíos elegidos expresamente.
    La ausencia de plan deja el campo sin rellenar.
    """
    if report is not None:
        if report["estado"]!="borrador":
            raise ValueError("Solo se pueden preparar borradores.")
        row=db.execute("SELECT alumno_id,curso_id,fecha,codigo,estado,revision FROM informes_demo WHERE id=?",(report["id"],)).fetchone()
        if row!=(aid,report["curso_id"],report["fecha"],report["codigo"],"borrador",report["revision"]):
            raise ValueError("Informe no disponible o modificado.")
        if set(values)!=set(report["contenido"]["campos"]):
            raise ValueError("Apartados incompatibles con el informe.")
    if not plans:
        raise ValueError("Prepare al menos un apartado.")
    result={}
    for key,plan in plans.items():
        if key not in values or key not in editable or not allowed(key,report):
            raise ValueError("Apartado no autorizado.")
        if values[key].strip():
            raise ValueError("El apartado ya contiene información; no se sustituirá.")
        style=plan["estilo"]
        notes=plan["notas"]
        tokens=plan["tokens"]
        if style not in STYLES:
            raise ValueError("Estilo no reconocido.")
        if report is None:
            if tokens: raise ValueError("La documentación institucional no admite evidencias individuales.")
            text=compose(key,style,notes,limit=5000)
            spec={"notas":notes,"estilo":style,"sha256_texto":fingerprint(text),"plantillas_pendientes":plan.get("plantillas_pendientes",[])}
        else:
            text,meta=draft(db,aid,report,key,style,notes,tokens)
            spec={**meta,"notas":notes,"tokens":list(tokens),"plantillas_pendientes":plan.get("plantillas_pendientes",[])}
        result[key]=(text,spec)
    return result
def validate_application(original,current,generated):
    """Comprobar el editor antes de modificar cualquier campo."""
    if set(original)!=set(current):
        raise ValueError("Los apartados del editor han cambiado.")
    for key,(text,spec) in generated.items():
        if key not in original or original[key]!=current[key] or current[key].strip():
            raise ValueError("El contenido del editor ha cambiado. Vuelva a preparar el borrador.")
        if not text.strip() or (spec is not None and spec["sha256_texto"]!=fingerprint(text)):
            raise ValueError("Borrador no válido.")
    return True

"""Trazabilidad local: referencias y huellas, no duplicación de datos narrativos.
No es firma digital ni historial inmutable frente a quien controla el almacén.
"""
from pathlib import Path
import os
from redaccion_local import fingerprint,eligible
from biblioteca_redaccion import fill,VERSION as LIB_VERSION
from laboratorio_plantillas import fill_approved,approved

def resource_root():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()/".local"/"share")/"Orienta360"/"plantillas-genericas"

def fragment(field,ref):
    if ref["tipo"]=="biblioteca":
        return fill(field,ref["tema"],ref["estilo"],ref["nota"])
    if ref["tipo"]=="recurso":
        return fill_approved(resource_root(),field,ref["paquete"],ref["indice"],ref["nota"])
    raise ValueError("Tipo de plantilla no admitido.")

def references(field,notes,refs):
    """Verificar fragmentos contra su origen y conservar solo identificadores y huellas."""
    result=[]
    if len(refs)>32: raise ValueError("Demasiadas referencias de plantilla.")
    for ref in refs:
        # Si el profesional ha editado o eliminado un fragmento, no atribuirlo a la plantilla.
        if ref["texto"] not in notes: continue
        if fragment(field,ref)!=ref["texto"]:
            raise ValueError("La plantilla ha cambiado. Revise el fragmento.")
        if ref["tipo"]=="biblioteca":
            meta={k:ref[k] for k in ("tipo","tema","estilo")}
            meta["version"]=LIB_VERSION
        else:
            meta={k:ref[k] for k in ("tipo","paquete","indice")}
        meta["sha256_fragmento"]=fingerprint(ref["texto"])
        if meta not in result:result.append(meta)
    return result

def source_status(db,aid,report,field,meta):
    """Consulta exacta de cada referencia, no limitada al listado de 100 registros."""
    issues=[]
    for src in meta.get("fuentes",[]):
        token=src["id"]
        bits=token.split(":")
        row=None
        if len(bits)==3 and bits[0]=="act" and bits[1].isdigit() and bits[2] in ("objetivo","resumen","acuerdos"):
            col=bits[2] # lista cerrada, nunca SQL libre
            row=db.execute(f"""SELECT i.fecha,d.{col} FROM intervenciones i JOIN actuaciones_detalle d ON d.intervencion_id=i.id
               WHERE i.id=? AND i.alumno_id=? AND i.curso_id=? AND i.fecha<=?""",
               (int(bits[1]),aid,report["curso_id"],report["fecha"])).fetchone()
        elif len(bits)==2 and bits[0]=="seg" and bits[1].isdigit():
            row=db.execute("""SELECT s.fecha,s.nota FROM seguimientos s JOIN intervenciones i ON i.id=s.intervencion_id
               WHERE s.id=? AND i.alumno_id=? AND i.curso_id=? AND s.fecha<=? AND i.fecha<=?""",
               (int(bits[1]),aid,report["curso_id"],report["fecha"],report["fecha"])).fetchone()
        if not row or row[0]!=src["fecha"] or not isinstance(row[1],str) or fingerprint(row[1])!=src["sha256"]:
            issues.append("Evidencia modificada o no disponible: "+token)
    return issues

def review_rows(db,aid,report,values,meta):
    rows=[]
    for field,text in values.items():
        m=meta.get(field)
        issues=[]
        if not text.strip(): state="Vacío"
        elif not m: state="Manual / sin procedencia acreditada"
        elif m.get("sha256_texto")!=fingerprint(text):state="Editado tras generación"
        else:
            issues=source_status(db,aid,report,field,m)
            state="Revisar evidencias" if issues else "Asistido · fuentes sin cambios"
        rows.append((field,state,len(m.get("fuentes",[])) if m else 0,len(m.get("plantillas",[])) if m else 0,issues))
    return rows

def assert_current(db,aid,report,values,meta):
    for field,state,_,__,issues in review_rows(db,aid,report,values,meta):
        if issues: raise ValueError("Revise las evidencias del apartado: "+field+". Regénere el texto o edítelo conscientemente.")

def history(content,values,meta,revision,review):
    """Historial acotado de cambios guardados; no guarda versiones de texto completo."""
    old=content["campos"]
    prior=content.get("redaccion_local",{})
    changes=[]
    for k,v in values.items():
        if old.get(k,"")!=v or prior.get(k)!=meta.get(k):
            changes.append({"apartado":k,"antes":fingerprint(old.get(k,"")),"despues":fingerprint(v),
                            "procedencia_anterior":bool(prior.get(k)),"procedencia_actual":bool(meta.get(k))})
    log=list(content.get("historial_redaccion",[]))
    log.append({"revision":revision+1,"revisado":bool(review),"cambios":changes})
    return log[-100:]

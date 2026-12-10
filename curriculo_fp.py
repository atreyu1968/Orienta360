"""Catálogo curricular local inicial. Resúmenes de consulta, no texto normativo íntegro.
Versionar nuevas entradas sin sustituir las referencias históricas de las medidas.
"""
import json
from expediente import clean
from solicitudes import active_enrolment
SOURCE="https://www.boe.es/buscar/doc.php?id=BOE-A-2009-19148"
VERSION="RD1631-2009-anexo-I-0443-v1"
CATALOG={
 "ADG": {"nombre":"Administración y Gestión","ciclos":{
  "GA":{"nombre":"Gestión Administrativa","etapa":"FPGM","modulos":{
   "0443":{"nombre":"Tratamiento de la documentación contable","nivel":2,"version":VERSION,
    "fuente":SOURCE,"estado":"Referencia estatal cotejada; comprobar currículo autonómico aplicable",
    "ra":{
     "RA1":{"resumen":"Preparación de justificantes contables","ce":{
       "a":"Identificación de documentos soporte","b":"Comprobación de controles internos","c":"Propuestas de corrección",
       "d":"Clasificación documental","e":"Seguridad y confidencialidad","f":"Archivo de justificantes","g":"Orden del puesto"}},
     "RA2":{"resumen":"Registro de operaciones habituales","ce":{
       "a":"Identificación de cuentas","b":"Codificación según PGC","c":"Determinación del debe y haber","d":"Registro de asientos",
       "e":"Libro de bienes de inversión","f":"Contabilización de liquidaciones de IVA (referencia estatal)","g":"Copias de seguridad","h":"Responsabilidad y confidencialidad"}},
     "RA3":{"resumen":"Contabilidad de un ejercicio completo","ce":{
       "a":"Identificación de hechos económicos","b":"Registro informático cronológico","c":"Balances de comprobación","d":"Operaciones previas al cierre",
       "e":"Amortizaciones, deterioros y regularización","f":"Resultado y balance final","g":"Preparación de información para memoria","h":"Elaboración de memoria","i":"Contraste de resultados"}},
     "RA4":{"resumen":"Verificación de cuentas y justificantes","ce":{
       "a":"Saldos con administraciones públicas","b":"Préstamos y créditos","c":"Circularización de saldos","d":"Amortización acumulada",
       "e":"Punteo de partidas","f":"Conciliación bancaria","g":"Comprobación previa al cierre","h":"Comunicación de errores","i":"Herramientas informáticas","j":"Seguridad y confidencialidad"}}
    }}
  }}
 }}
}
PREFIX="CURRICULO:"
def modules():
    for family,f in CATALOG.items():
        for cycle,c in f["ciclos"].items():
            for module,m in c["modulos"].items():
                yield family,cycle,module,f,c,m
def find_module(family,cycle,module):
    try:
        f=CATALOG[family]
        c=f["ciclos"][cycle]
        return f,c,c["modulos"][module]
    except KeyError:
        raise ValueError("Módulo no disponible en el catálogo local.") from None
def available(db,aid,course,day):
    mid=active_enrolment(db,aid,course,day)
    stage,code,level=db.execute("""SELECT e.etapa,e.codigo,g.nivel FROM matriculas m
      JOIN grupos g ON g.id=m.grupo_id JOIN ensenanzas e ON e.id=g.ensenanza_id WHERE m.id=?""",(mid,)).fetchone()
    return [(f,c,m,v) for f,c,m,_,cy,v in modules() if (cy["etapa"],c,v["nivel"])==(stage,code,level)]
def make_reference(db,aid,course,day,family,cycle,module,ra,criteria):
    f,c,m=find_module(family,cycle,module)
    if not any((a,b,d)==(family,cycle,module) for a,b,d,_ in available(db,aid,course,day)):
        raise ValueError("El módulo no corresponde al ciclo y nivel de la matrícula en esa fecha.")
    if ra not in m["ra"]:
        raise ValueError("Resultado de aprendizaje inexistente.")
    if not isinstance(criteria,(tuple,list)) or not criteria or len(criteria)!=len(set(criteria)):
        raise ValueError("Seleccione al menos un criterio, sin duplicados.")
    r=m["ra"][ra]
    if any(ce not in r["ce"] for ce in criteria):
        raise ValueError("Criterio no perteneciente al resultado de aprendizaje.")
    data={"familia":family,"ciclo":cycle,"modulo":module,"ra":ra,"ce":sorted(criteria),
          "version":m["version"],"fuente":m["fuente"],"nombre":m["nombre"]}
    return PREFIX+json.dumps(data,ensure_ascii=False,separators=(",",":"))
def describe(reference):
    if not reference.startswith(PREFIX):
        return "Referencia manual, sin cotejo automático: "+reference if reference else ""
    r=json.loads(reference[len(PREFIX):])
    return f"{r['modulo']} · {r['nombre']} | {r['ra']} · CE {', '.join(r['ce'])}\nVersión: {r['version']}\nFuente: {r['fuente']}"

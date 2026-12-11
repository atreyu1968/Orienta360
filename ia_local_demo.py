"""Banco experimental de IA local: solo casos sintéticos cerrados.
No importa módulos de expedientes, no acepta notas libres y no guarda respuestas.
El servicio Ollama es externo al proceso; su aislamiento debe comprobarlo TIC.
"""
import http.client
import json
import re

HOST="127.0.0.1"
PORT=11434
MAX_BYTES=262144
# Identificadores exactos de modelos pequeños. Nunca descarga modelos.
MODELS=("qwen2.5:1.5b","qwen2.5:3b","qwen2.5:7b","llama3.2:1b","llama3.2:3b","gemma3:1b","gemma3:4b")
SAMPLES={
 "consignas":("Comprensión de consignas","En una actividad ficticia se dieron tres instrucciones por escrito. Se completaron dos pasos sin ayuda. Para el tercer paso se ofreció una aclaración."),
 "organizacion":("Organización de tareas","En una sesión ficticia se utilizó una lista de cuatro tareas. Se anotaron tres como finalizadas. No consta si la cuarta se completó después."),
 "orientacion":("Orientación académica","En una entrevista ficticia se comunicó interés por dos itinerarios. Se facilitó información general sobre sus requisitos. No consta una decisión."),
 "seguimiento":("Seguimiento educativo","En una revisión ficticia se compararon dos registros. En el primero se anotaron tres actividades realizadas y en el segundo cuatro. No se valoró la eficacia de la medida."),
 "memoria":("Memoria institucional","En un periodo de demostración se programaron cinco actividades colectivas y se realizaron cuatro. Una quedó pendiente por un cambio de calendario.")
}
OPERATIONS={"reformular":"Mejora la claridad y la cohesión en castellano de España, con estilo profesional descriptivo.",
 "resumir":"Resume en un máximo de dos frases, conservando todas las cantidades, límites e incertidumbres."}

def _http(path,body=None):
    if path not in ("/api/tags","/api/generate"):raise ValueError("Ruta no permitida.")
    if (path=="/api/tags")!=(body is None):raise ValueError("Método no permitido.")
    conn=http.client.HTTPConnection(HOST,PORT,timeout=60 if body is not None else 5)
    try:
        # HTTPConnection directo: sin DNS externo, proxy, redirecciones ni fallback.
        conn.request("GET" if body is None else "POST",path,body=None if body is None else json.dumps(body,ensure_ascii=False).encode("utf-8"),headers={"Content-Type":"application/json","Accept":"application/json","Connection":"close"})
        res=conn.getresponse()
        if res.status!=200:raise ValueError("Servicio local no disponible o respuesta no autorizada.")
        data=res.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:raise ValueError("Respuesta demasiado extensa.")
        value=json.loads(data.decode("utf-8"))
        if type(value) is not dict:raise ValueError("Respuesta no válida.")
        return value
    except (OSError,http.client.HTTPException,UnicodeError,ValueError,RecursionError):
        raise ValueError("No se pudo verificar la respuesta del servicio local. Compruebe Ollama y su configuración.") from None
    finally:conn.close()

def installed():
    rows=_http("/api/tags").get("models")
    if type(rows) is not list:raise ValueError("Catálogo local no válido.")
    result={}
    for m in rows:
        if type(m) is not dict:continue
        name=m.get("name")
        digest=m.get("digest")
        details=m.get("details")
        if type(name) is not str or name not in MODELS or m.get("model",name)!=name:continue
        if type(digest) is not str or re.fullmatch(r"[a-f0-9]{64}",digest) is None:continue
        if type(details) is not dict or details.get("format")!="gguf":continue
        if any(m.get(k) or details.get(k) for k in ("remote_model","remote_host","cloud","remote")):continue
        if name in result:raise ValueError("Modelo duplicado.")
        result[name]=digest
    return result

def generate(sample,operation,model,digest,confirmed=False):
    if confirmed is not True:raise ValueError("Confirme la prueba sintética y el aislamiento de Ollama.")
    if type(sample) is not str or sample not in SAMPLES or type(operation) is not str or operation not in OPERATIONS or type(model) is not str or model not in MODELS:
        raise ValueError("Parámetros de catálogo no válidos. No se acepta texto de expedientes.")
    if installed().get(model)!=digest or not digest:raise ValueError("Modelo no instalado o modificado.")
    original=SAMPLES[sample][1]
    result=_http("/api/generate",{"model":model,"system":"Eres un asistente de redacción de casos inventados. No añadas hechos, diagnósticos, recomendaciones ni decisiones. Conserva negaciones, cantidades y límites. Devuelve únicamente el texto.",
     "prompt":OPERATIONS[operation]+"\nTexto de demostración:\n"+original,"stream":False,"keep_alive":0,"options":{"temperature":0.1,"num_ctx":2048,"num_predict":384}})
    if result.get("done") is not True or result.get("done_reason")!="stop" or result.get("model")!=model:
        raise ValueError("Generación incompleta o modelo inesperado.")
    text=result.get("response")
    if type(text) is not str or not text.strip() or len(text)>4000 or any(ord(c)<32 and c not in "\n\t" for c in text):
        raise ValueError("Texto generado no válido.")
    if installed().get(model)!=digest:raise ValueError("El modelo ha cambiado durante la prueba.")
    return {"original":original,"propuesta":text.strip(),"modelo":model,"digest":digest,"operacion":operation,
            "advertencia":"Resultado experimental no validado. Compare hechos, cantidades, negaciones e incertidumbres."}

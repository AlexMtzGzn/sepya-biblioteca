import re
import time
import threading
import unicodedata
import xml.etree.ElementTree as ET
import httpx
from app.services.dewey_metadatos import metadatos, campos
from app.services.dewey_service import recomendar

URL = 'http://lx2.loc.gov:210/LCDB'
NS = {'s':'http://www.loc.gov/zing/srw/', 'm':'http://www.loc.gov/MARC21/slim'}
_cache = {}
_lock = threading.Lock()
_ultima = 0.0

def normal(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s).casefold() if c.isalnum())

def interpretar(xml):
    if len(xml)>2000000 or re.search(rb'<!\s*(DOCTYPE|ENTITY)',xml,re.I):
        raise ValueError('XML no permitido')
    root=ET.fromstring(xml)
    if root.tag != '{'+NS['s']+'}searchRetrieveResponse' or root.find('s:diagnostics',NS) is not None:
        raise ValueError('Respuesta SRU invalida o diagnostico')
    total=int(root.findtext('s:numberOfRecords',namespaces=NS))
    registros=[]
    for r in root.findall('s:records/s:record/s:recordData/m:record',NS):
        fields=[]
        for f in r:
            tag=f.get('tag')
            if f.tag.endswith('}controlfield'):
                fields.append({tag:f.text or ''})
            elif f.tag.endswith('}datafield'):
                fields.append({tag:{'ind1':f.get('ind1',' '),'ind2':f.get('ind2',' '),'subfields':[{s.get('code'):s.text or ''} for s in f.findall('m:subfield',NS)]}})
        registros.append({'fields':fields,'leader':r.findtext('m:leader',namespaces=NS)})
    if total and not registros: raise ValueError('Sin registros MARCXML interpretables')
    return total, registros

def consultar(q):
    global _ultima
    with _lock:
        ahora=time.monotonic()
        if q in _cache and ahora-_cache[q][0]<3600: return _cache[q][1]
        time.sleep(max(0,1-(ahora-_ultima)))
        _ultima=time.monotonic()
        with httpx.Client(timeout=httpx.Timeout(8,connect=4),follow_redirects=False) as c:
            with c.stream('GET',URL,params={'version':'1.1','operation':'searchRetrieve','query':q,'maximumRecords':10,'recordSchema':'marcxml'}) as r:
                r.raise_for_status()
                data=bytearray()
                for chunk in r.iter_bytes():
                    data.extend(chunk)
                    if len(data)>2000000: raise ValueError('Respuesta demasiado grande')
        resultado=interpretar(bytes(data))
        if len(_cache)>=256: _cache.pop(next(iter(_cache)))
        _cache[q]=(time.monotonic(),resultado)
        return resultado

def ampliar_loc(resultado, signatura, buscar=consultar):
    meta=resultado['metadatos']; opciones={o['dewey']:o for o in resultado['opciones']}
    avisos=resultado['avisos']; vistos=set(); hallazgos=[]; exactos=False
    def procesar(q, por_isbn):
        nonlocal exactos
        total, registros=buscar(q)
        if total>len(registros): avisos.append('LOC: resultados limitados para '+q)
        for marc in registros:
            m=metadatos(marc)
            exacto=bool(set(meta['isbn13']) & set(m['isbn13']))
            titulo=bool({normal(x) for x in meta['titulo'] if normal(x)} & {normal(x) for x in m['titulo'] if normal(x)})
            autor=bool({normal(x) for x in meta['autor'] if normal(x)} & {normal(x) for x in m['autor'] if normal(x)})
            if not (titulo and autor and (exacto or not por_isbn)): continue
            rid=next((f['001'] for f in marc['fields'] if '001' in f),None)
            lccn=next(iter(campos(marc,'010','a')), '').strip()
            clave=rid or lccn
            if not clave or clave in vistos: continue
            vistos.add(clave)
            propuestas=recomendar(marc)['opciones']
            hallazgos.append({'registro_id':rid,'lccn':lccn,'coincidencia':'isbn' if exacto else 'titulo_autor','clasificaciones_originales':campos(marc,'082','a'),'dewey_numericos':[o['dewey'] for o in propuestas]})
            if exacto and propuestas: exactos=True
            for o in propuestas:
                codigo=o['dewey']; comp=resultado['complemento_propuesto']
                destino=opciones.setdefault(codigo,{'dewey':codigo,'evidencias':[],'signatura_propuesta':f'{codigo} {comp}' if comp else None})
                destino['evidencias'].extend({**e,'fuente':'Library of Congress MARC21 082$a','registro_id':rid,'lccn':lccn,'coincidencia':'isbn' if exacto else 'titulo_autor','transporte':'http','requiere_revision':True} for e in o['evidencias'])
    estado='consultado'
    try:
        variantes=[]
        for isbn in meta['isbn13'][:2]:
            variantes.append(isbn)
            if isbn.startswith('978'):
                base=isbn[3:12]; d=(-sum((10-i)*int(x) for i,x in enumerate(base)))%11
                variantes.append(base+('X' if d==10 else str(d)))
        for v in dict.fromkeys(variantes): procesar('bath.isbn='+v,True)
        if not exactos and meta['titulo'] and meta['autor']:
            t=re.sub(r'[^\w\s-]',' ',meta['titulo'][0]).strip()[:150]
            if t: procesar('dc.title="'+t+'"',False)
    except (httpx.HTTPError,ValueError,ET.ParseError) as exc:
        estado='error'; avisos.append('LOC: consulta incompleta ('+type(exc).__name__+')')
    resultado['opciones']=list(opciones.values())
    resultado['fuentes_externas']={'loc':{'estado':estado,'registros':hallazgos}}
    resultado['estado']='sin_evidencia' if not opciones else 'conflicto' if len(opciones)>1 else 'revisar_propuesta'
    if len(opciones)==1 and signatura and next(iter(opciones.values()))['signatura_propuesta']==signatura:
        resultado['estado']='clasificacion_correcta'
    return resultado

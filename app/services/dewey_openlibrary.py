import json
import re
import threading
import time
import httpx
from app.services.dewey_metadatos import isbn13
from app.services.dewey_service import normalizar_dewey
from app.services.dewey_loc import normal

_lock = threading.Lock()
_cache = {}
_ultima = 0.0

def consultar(isbn):
    global _ultima
    with _lock:
        ahora = time.monotonic()
        if isbn in _cache and ahora - _cache[isbn][0] < 3600:
            return _cache[isbn][1]
        time.sleep(max(0, 1.1 - (ahora - _ultima)))
        _ultima = time.monotonic()
        with httpx.Client(timeout=httpx.Timeout(8, connect=4), follow_redirects=False) as c:
            with c.stream('GET', 'https://openlibrary.org/api/books', params={'bibkeys':'ISBN:'+isbn,'format':'json','jscmd':'data'}) as r:
                r.raise_for_status()
                data = bytearray()
                for chunk in r.iter_bytes():
                    data.extend(chunk)
                    if len(data)>2000000: raise ValueError('Respuesta demasiado grande')
        d = json.loads(data)
        if not isinstance(d, dict): raise ValueError('Respuesta invalida')
        registro = d.get('ISBN:'+isbn)
        if len(_cache)>=256: _cache.pop(next(iter(_cache)))
        _cache[isbn]=(time.monotonic(),registro)
        return registro

def textos(d,k):
    v=d.get(k,[])
    return [x for x in v if isinstance(x,str)] if isinstance(v,list) else []

def ampliar_openlibrary(resultado, signatura, buscar=consultar):
    meta=resultado['metadatos']; opciones={o['dewey']:o for o in resultado['opciones']}
    fuentes=resultado.setdefault('fuentes_externas',{})
    loc=fuentes.get('loc',{}).get('registros',[])
    registros=[]; vistos=set(); estado='consultado' if meta['isbn13'] else 'sin_isbn'
    if len(meta['isbn13'])>2: resultado['avisos'].append('Open Library: consulta limitada a dos ISBN')
    for isbn in meta['isbn13'][:2]:
        try:
            d=buscar(isbn)
            if d is None: continue
            if not isinstance(d,dict): raise ValueError('Registro invalido')
            ids=d.get('identifiers',{}); clas=d.get('classifications',{})
            if not isinstance(ids,dict) or not isinstance(clas,dict): raise ValueError('Metadatos invalidos')
            key=d.get('key',''); titulo=d.get('title','')
            if not isinstance(key,str) or not re.fullmatch(r'/books/OL[0-9]+M',key): continue
            if not isinstance(titulo,str) or normal(titulo) not in {normal(t) for t in meta['titulo']}: continue
            if isbn not in {isbn13(x) for x in textos(ids,'isbn_10')+textos(ids,'isbn_13')}: continue
            autores=d.get('authors',[])
            if not isinstance(autores,list): raise ValueError('Autores invalidos')
            nombres=[a['name'] for a in autores if isinstance(a,dict) and isinstance(a.get('name'),str)]
            def tokens(s): return sorted(normal(x) for x in re.findall(r'[^\W_]+',s) if normal(x))
            if not any(tokens(a)==tokens(b) for a in meta['autor'] for b in nombres):
                resultado['avisos'].append('Open Library: autor no confirmado para '+isbn); continue
            if key in vistos: continue
            vistos.add(key)
            lccn=textos(ids,'lccn'); originales=textos(clas,'dewey_decimal_class')
            compartidos=sorted(set(lccn)&{r.get('lccn') for r in loc if r.get('lccn')})
            codigos=sorted({n for x in originales if (n:=normalizar_dewey(x))})
            registros.append({'registro_id':key.split('/')[-1],'isbn':isbn,'titulo':titulo,'autores':nombres,'lccn':lccn,'oclc':textos(ids,'oclc'),'lccn_compartidos_loc':compartidos,'clasificaciones_originales':originales,'dewey_numericos':codigos,'fecha':d.get('publish_date'),'materias':[s['name'] for s in (d.get('subjects') or []) if isinstance(s,dict) and isinstance(s.get('name'),str)][:100]})
            for codigo in codigos:
                comp=resultado['complemento_propuesto']
                o=opciones.setdefault(codigo,{'dewey':codigo,'evidencias':[],'signatura_propuesta':f'{codigo} {comp}' if comp else None})
                o['evidencias'].extend({'fuente':'Open Library dewey_decimal_class','original':x,'edicion':None,'registro_id':key.split('/')[-1],'lccn':lccn,'lccn_compartidos_loc':compartidos,'coincidencia':'isbn','transporte':'https','requiere_revision':True} for x in dict.fromkeys(originales) if normalizar_dewey(x)==codigo)
        except (httpx.HTTPError,ValueError,TypeError) as exc:
            estado='error'; resultado['avisos'].append('Open Library: consulta incompleta ('+type(exc).__name__+')')
    fuentes['openlibrary']={'estado':estado,'registros':registros}
    resultado['opciones']=list(opciones.values())
    resultado['estado']='sin_evidencia' if not opciones else 'conflicto' if len(opciones)>1 else 'revisar_propuesta'
    if len(opciones)==1 and signatura and next(iter(opciones.values()))['signatura_propuesta']==signatura: resultado['estado']='clasificacion_correcta'
    return resultado

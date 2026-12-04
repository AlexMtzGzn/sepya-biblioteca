import json
from app.services.dewey_metadatos import metadatos
from app.services.dewey_service import recomendar

def leer_marc(k, bid):
    url=f"{k.base_url}/api/v1/biblios/{bid}"
    def consulta():
        return k.client.get(url,headers={"Authorization":f"Bearer {k.get_token()}","Accept":"application/marc-in-json"})
    r=consulta()
    if r.status_code==401:
        k.authenticate()
        r=consulta()
    r.raise_for_status()
    return r.json()

def ampliar(k, bid, marc, signatura):
    resultado=recomendar(marc)
    meta=metadatos(marc)
    opciones={o["dewey"]:o for o in resultado["opciones"]}
    vistos={bid}
    avisos=[]
    for isbn in meta["isbn13"]:
        variantes={isbn}
        if isbn.startswith("978"):
            base=isbn[3:12]
            dig=(-sum((10-i)*int(x) for i,x in enumerate(base)))%11
            variantes.add(base+("X" if dig==10 else str(dig)))
        for variante in sorted(variantes):
            for pagina in range(1,4):
                registros=k.get("biblios",params={"q":json.dumps({"isbn":{"-like":f"%{variante}%"}}),"_page":pagina,"_per_page":20})
                if not isinstance(registros,list): raise ValueError("Respuesta bibliografica invalida")
                for registro in registros:
                    otro=int(registro["biblio_id"])
                    if otro in vistos: continue
                    vistos.add(otro)
                    externo=leer_marc(k,otro)
                    if not set(meta["isbn13"]).intersection(metadatos(externo)["isbn13"]): continue
                    for o in recomendar(externo)["opciones"]:
                        codigo=o["dewey"]
                        comp=resultado["complemento_propuesto"]
                        destino=opciones.setdefault(codigo,{"dewey":codigo,"evidencias":[],"signatura_propuesta":f"{codigo} {comp}" if comp else None})
                        destino["evidencias"].extend({**e,"fuente":"Koha registro coincidente por ISBN", "biblio_id":otro} for e in o["evidencias"])
                if len(registros)<20: break
            else: avisos.append("Busqueda limitada a 60 registros por variante ISBN")
    resultado["opciones"]=list(opciones.values())
    resultado["metadatos"]=meta
    resultado["avisos"]=avisos
    resultado["estado"]="sin_evidencia" if not opciones else "conflicto" if len(opciones)>1 else "revisar_propuesta"
    if len(opciones)==1 and signatura and next(iter(opciones.values()))["signatura_propuesta"]==signatura:
        resultado["estado"]="clasificacion_correcta"
    return resultado

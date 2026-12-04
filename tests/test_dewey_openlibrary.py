from app.services.dewey_openlibrary import ampliar_openlibrary
import httpx

def base():
    return {'metadatos':{'isbn13':['9780316234870'],'titulo':['The wing on a flea :'],'autor':['Emberley, Ed.']},'opciones':[{'dewey':'516','evidencias':[],'signatura_propuesta':'516 EMB'}],'complemento_propuesto':'EMB','avisos':[],'fuentes_externas':{'loc':{'registros':[{'lccn':'00049725'}]}}}

def registro():
    return {'key':'/books/OL6789506M','title':'The wing on a flea','authors':[{'name':'Ed Emberley'}],'identifiers':{'isbn_10':['0316234877'],'lccn':['00049725']},'classifications':{'dewey_decimal_class':['516']}}

def test_ol_coincidencia():
    r=ampliar_openlibrary(base(),'516 EMB',lambda _:registro())
    assert r['estado']=='clasificacion_correcta'
    assert r['opciones'][0]['evidencias'][0]['lccn_compartidos_loc']==['00049725']

def test_ol_sin_dewey():
    d=registro(); d['classifications']={}; d['subjects']=[{'name':'005.1'}]
    r=ampliar_openlibrary(base(),None,lambda _:d)
    assert len(r['opciones'])==1 and not r['opciones'][0]['evidencias']
    assert r['fuentes_externas']['openlibrary']['registros']

def test_ol_conflicto():
    d=registro(); d['classifications']['dewey_decimal_class']=['517']
    assert ampliar_openlibrary(base(),None,lambda _:d)['estado']=='conflicto'

def test_ol_isbn_incorrecto():
    d=registro(); d['identifiers']['isbn_10']=['0156013924']
    assert not ampliar_openlibrary(base(),None,lambda _:d)['fuentes_externas']['openlibrary']['registros']

def test_ol_error():
    def falla(_): raise httpx.ConnectError('offline')
    r=ampliar_openlibrary(base(),'516 EMB',falla)
    assert r['estado']=='clasificacion_correcta' and r['fuentes_externas']['openlibrary']['estado']=='error'

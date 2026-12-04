from app.services.dewey_loc import interpretar, ampliar_loc
from app.services.dewey_metadatos import metadatos
from app.services.dewey_service import recomendar
import httpx
XML=b'''<s:searchRetrieveResponse xmlns:s="http://www.loc.gov/zing/srw/" xmlns:m="http://www.loc.gov/MARC21/slim"><s:numberOfRecords>1</s:numberOfRecords><s:records><s:record><s:recordData><m:record><m:controlfield tag="001">123</m:controlfield><m:datafield tag="020"><m:subfield code="a">0316234877</m:subfield></m:datafield><m:datafield tag="245"><m:subfield code="a">The wing on a flea :</m:subfield></m:datafield><m:datafield tag="100"><m:subfield code="a">Emberley, Ed.</m:subfield></m:datafield><m:datafield tag="082"><m:subfield code="a">516</m:subfield><m:subfield code="2">21</m:subfield></m:datafield></m:record></s:recordData></s:record></s:records></s:searchRetrieveResponse>'''
def base():
    m=interpretar(XML)[1][0]; r=recomendar(m); r.update(metadatos=metadatos(m),avisos=[]); return r

def test_loc_deduplicar():
    r=ampliar_loc(base(),'516 EMB',lambda q: interpretar(XML))
    assert len(r['opciones'][0]['evidencias'])==2
    assert r['estado']=='clasificacion_correcta'
    assert len(r['fuentes_externas']['loc']['registros'])==1

def test_loc_error():
    def falla(q): raise httpx.ConnectError('offline')
    r=ampliar_loc(base(),None,falla)
    assert r['opciones'][0]['dewey']=='516'
    assert r['fuentes_externas']['loc']['estado']=='error'

def test_loc_conflicto():
    r=ampliar_loc(base(),'516 EMB',lambda q: interpretar(XML.replace(b'>516<',b'>517<')))
    assert r['estado']=='conflicto'

def test_loc_otro_autor():
    r=ampliar_loc(base(),None,lambda q: interpretar(XML.replace(b'Emberley, Ed.',b'Otro, Autor')))
    assert not r['fuentes_externas']['loc']['registros']

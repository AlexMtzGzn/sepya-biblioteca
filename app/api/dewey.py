import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.koha_client import KohaClient
from app.services.dewey_interno import ampliar, leer_marc
from app.services.dewey_loc import ampliar_loc
from app.services.dewey_openlibrary import ampliar_openlibrary

router = APIRouter(prefix="/dewey", tags=["Dewey"])

class Solicitud(BaseModel):
    codigo_barras: str = Field(min_length=1, max_length=128)

@router.post("/recomendar")
def recomendar_ejemplar(solicitud: Solicitud):
    codigo = solicitud.codigo_barras.strip()
    if not codigo:
        raise HTTPException(422, "Codigo vacio")
    k = KohaClient()
    try:
        item = k.get_item_by_barcode(codigo)
        if not item or item.get("external_id") != codigo:
            raise HTTPException(404, "Ejemplar no encontrado")
        biblio_id = int(item["biblio_id"])
        resultado = ampliar(k, biblio_id, leer_marc(k, biblio_id), item.get("callnumber"))
        resultado = ampliar_loc(resultado, item.get("callnumber"))
        resultado = ampliar_openlibrary(resultado, item.get("callnumber"))
        return {"item_id": item["item_id"], "biblio_id": biblio_id, "codigo_barras": codigo, "signatura_actual": item.get("callnumber"), **resultado, "escritura_habilitada": False}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(502, "No fue posible interpretar el registro de Koha") from exc
    finally:
        k.close()

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.koha_client import KohaClient
from app.services.dewey_service import recomendar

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
        r = k.client.get(f"{k.base_url}/api/v1/biblios/{biblio_id}", headers={"Authorization": f"Bearer {k.get_token()}", "Accept": "application/marc-in-json"})
        r.raise_for_status()
        resultado = recomendar(r.json())
        return {"item_id": item["item_id"], "biblio_id": biblio_id, "codigo_barras": codigo, "signatura_actual": item.get("callnumber"), **resultado, "escritura_habilitada": False}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(502, "No fue posible interpretar el registro de Koha") from exc
    finally:
        k.close()

from app.core.institucional import validar_filtros
import json
import httpx
from fastapi import APIRouter, HTTPException, Query
from typing import Literal
from app.services.koha_client import KohaClient

router = APIRouter(prefix="/catalogo", tags=["Catálogo"])

@router.get("")
def buscar(q: str = Query("", max_length=200), campo: Literal["titulo", "autor", "isbn", "barcode"] = "titulo", colegio: Literal["", "CMV", "CSF"] = "", ubicacion: Literal["", "PRE", "ELE", "HS"] = "", pagina: int = Query(1, ge=1)):
    ubicacion = validar_filtros(colegio, ubicacion)
    k = KohaClient()
    try:
        filtros = {}
        if colegio: filtros["collection_code"] = colegio
        if ubicacion: filtros["location"] = ubicacion
        q = q.strip()
        if campo == "barcode" and q:
            item = k.get_item_by_barcode(q)
            libros = [k.get_biblio(item["biblio_id"])] if item and all(item.get(a)==b for a,b in filtros.items()) and pagina == 1 else []
            return {"resultados": libros, "siguiente": False}
        consulta = {}
        if q:
            consulta[{"titulo":"title", "autor":"author", "isbn":"isbn", "barcode":"title"}[campo]] = {"like": "%" + q + "%"}
        # Paginar títulos; los filtros institucionales se aplican a sus ejemplares.
        libros = k.get("biblios", params={"q": json.dumps(consulta), "_page": pagina, "_per_page": 20})
        resultados = []
        for libro in libros:
            if filtros and not k.buscar_ejemplares({**filtros, "biblio_id": libro["biblio_id"]}, 1, 1):
                continue
            resultados.append(libro)
        return {"resultados": resultados, "siguiente": len(libros)==20}
    except httpx.HTTPError:
        raise HTTPException(502, "No fue posible consultar el catálogo de Koha")
    finally:
        k.close()

@router.get("/{biblio_id}/ejemplares")
def ejemplares(biblio_id: int, colegio: Literal["", "CMV", "CSF"] = "", ubicacion: Literal["", "PRE", "ELE", "HS"] = "", pagina: int = Query(1, ge=1)):
    filtros = {"biblio_id": biblio_id}
    if colegio: filtros["collection_code"] = colegio
    ubicacion = validar_filtros(colegio, ubicacion)
    if ubicacion: filtros["location"] = ubicacion
    k = KohaClient()
    try:
        items = k.buscar_ejemplares(filtros, pagina, 50)
        return {"resultados": items, "siguiente": len(items)==50}
    except httpx.HTTPError:
        raise HTTPException(502, "No fue posible consultar los ejemplares")
    finally:
        k.close()

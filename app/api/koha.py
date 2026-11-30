import httpx

from fastapi import APIRouter, HTTPException
from app.services.koha_client import KohaClient

router = APIRouter(tags=["Koha"])


@router.get("/koha/status")
def koha_status():
    koha = KohaClient()

    try:
        koha.authenticate()

        return {
            "servicio": "Koha",
            "conexion": "correcta",
            "autenticacion": "OAuth2",
        }

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="No fue posible conectar con Koha",
        )

    finally:
        koha.close()


@router.get("/ejemplares/{barcode}")
def consultar_ejemplar(barcode: str):
    koha = KohaClient()

    try:
        libro = koha.get_book_by_barcode(barcode)

        if libro is None:
            raise HTTPException(
                status_code=404,
                detail="Ejemplar no encontrado",
            )

        return libro

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Error de comunicacion con Koha",
        )

    finally:
        koha.close()

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.config import settings


BASE_DIR = Path(__file__).resolve().parents[1]

router = APIRouter(
    tags=["Interfaz web"],
)

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


@router.get("/biblioteca", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="pages/dashboard.html",
        context={
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "page_title": "Panel principal",
            "active_page": "dashboard",
        },
    )


import httpx
from app.services.koha_client import KohaClient


@router.get("/biblioteca/ejemplares", response_class=HTMLResponse)
def ejemplares(request: Request, barcode: str = ""):

    barcode = barcode.strip()
    libro = None
    error = None

    if barcode:
        koha = KohaClient()

        try:
            libro = koha.get_book_by_barcode(barcode)

            if libro is None:
                error = "No se encontro el ejemplar solicitado."

        except httpx.HTTPError:
            error = "No fue posible establecer comunicacion con Koha."

        finally:
            koha.close()

    return templates.TemplateResponse(
        request=request,
        name="pages/ejemplares.html",
        context={
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "page_title": "Consulta de ejemplares",
            "active_page": "ejemplares",
            "barcode": barcode,
            "libro": libro,
            "error": error,
            "colegios": {
                "CMV": "Colegio Monteverde",
                "CSF": "Colegio Santa Fe",
            },
            "ubicaciones": {
                "PRE": "Preschool",
                "ELE": "Elementary",
                "HS": "High School",
            },
        },
    )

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
@router.get(
    "/biblioteca/plantillas",
    response_class=HTMLResponse,
)
def plantillas(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="pages/plantillas.html",
        context={
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "page_title": "Plantillas de etiquetas",
            "active_page": "plantillas",
        },
    )
@router.get(
    "/biblioteca/plantillas/{plantilla_id}/editar",
    response_class=HTMLResponse,
)
def editar_plantilla(request: Request, plantilla_id: int):

    return templates.TemplateResponse(
        request=request,
        name="pages/editor_plantilla.html",
        context={
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "page_title": "Editar plantilla",
            "active_page": "plantillas",
            "plantilla_id": plantilla_id,
        },
    )
@router.get(
    "/biblioteca/plantillas/nueva",
    response_class=HTMLResponse,
)
def nueva_plantilla(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="pages/editor_plantilla.html",
        context={
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "page_title": "Nueva plantilla",
            "active_page": "plantillas",
            "plantilla_id": 0,
        },
    )
@router.get(
    "/biblioteca/impresiones",
    response_class=HTMLResponse,
)
def impresiones(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="pages/impresiones.html",
        context={
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "page_title": "Impresión de etiquetas",
            "active_page": "impresiones",
        },
    )
@router.get("/biblioteca/impresiones/historial", response_class=HTMLResponse)
def historial_impresiones(request: Request):
    return templates.TemplateResponse(request=request, name="pages/historial_impresiones.html", context={"app_name": settings.APP_NAME, "app_version": settings.APP_VERSION, "page_title": "Historial de impresiones", "active_page": "impresiones"})


@router.get("/biblioteca/catalogo", response_class=HTMLResponse)
def catalogo(request: Request):
    return templates.TemplateResponse(request=request, name="pages/catalogo.html", context={"app_name": settings.APP_NAME, "app_version": settings.APP_VERSION, "page_title": "Catálogo bibliográfico", "active_page": "catalogo"})


@router.get("/biblioteca/inventarios", response_class=HTMLResponse)
def inventarios_web(request: Request):
    return templates.TemplateResponse(request=request, name="pages/inventarios.html", context={"app_name": settings.APP_NAME, "app_version": settings.APP_VERSION, "page_title": "Inventarios", "active_page": "inventarios", "inventario_id": 0})

@router.get("/biblioteca/inventarios/{inventario_id}", response_class=HTMLResponse)
def inventario_web(request: Request, inventario_id: int):
    return templates.TemplateResponse(request=request, name="pages/inventarios.html", context={"app_name": settings.APP_NAME, "app_version": settings.APP_VERSION, "page_title": "Detalle de inventario", "active_page": "inventarios", "inventario_id": inventario_id})

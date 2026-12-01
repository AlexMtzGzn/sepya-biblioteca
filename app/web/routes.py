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

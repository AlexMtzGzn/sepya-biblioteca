
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.api.koha import router as koha_router
from app.api.etiquetas import router as etiquetas_router
from app.api.plantillas import router as plantillas_router
from app.web.routes import router as web_router


BASE_DIR = Path(__file__).resolve().parent


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Sistema de gestion bibliotecaria del Instituto SEPYA",
)


app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)


@app.get("/", tags=["Sistema"])
def home():
    return {
        "sistema": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "estado": "activo",
    }


@app.get("/api/v1/health", tags=["Sistema"])
def health():
    return {"status": "ok"}


app.include_router(
    koha_router,
    prefix="/api/v1",
)

app.include_router(
    etiquetas_router,
    prefix="/api/v1",
)

app.include_router(
    plantillas_router,
    prefix="/api/v1",
)

app.include_router(web_router)

from app.api.impresiones import router as impresiones_router

app.include_router(impresiones_router, prefix="/api/v1")

from app.api.catalogo import router as catalogo_router
app.include_router(catalogo_router, prefix="/api/v1")

from app.api.inventarios import router as inventarios_router
app.include_router(inventarios_router, prefix="/api/v1")

from app.api.dewey import router as dewey_router
app.include_router(dewey_router, prefix="/api/v1")

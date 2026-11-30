from fastapi import FastAPI

from app.core.config import settings
from app.api.koha import router as koha_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Sistema de gestion bibliotecaria del Instituto SEPYA",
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

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME = "SEPYA Biblioteca"
    APP_VERSION = "0.1.0"

    KOHA_BASE_URL = os.getenv("KOHA_BASE_URL", "").rstrip("/")
    KOHA_CLIENT_ID = os.getenv("KOHA_CLIENT_ID", "")
    KOHA_CLIENT_SECRET = os.getenv("KOHA_CLIENT_SECRET", "")

    KOHA_TIMEOUT = 30

    @classmethod
    def validate(cls):
        required = (
            "KOHA_BASE_URL",
            "KOHA_CLIENT_ID",
            "KOHA_CLIENT_SECRET",
        )

        for name in required:
            if not getattr(cls, name):
                raise RuntimeError(f"Falta configurar {name}")


settings = Settings()
settings.validate()

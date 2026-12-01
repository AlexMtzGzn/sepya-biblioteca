import time
import httpx

from app.core.config import settings


class KohaClient:

    def __init__(self):
        self.base_url = settings.KOHA_BASE_URL
        self.client_id = settings.KOHA_CLIENT_ID
        self.client_secret = settings.KOHA_CLIENT_SECRET

        self.token = None
        self.token_expiration = 0

        self.client = httpx.Client(
            timeout=settings.KOHA_TIMEOUT
        )

    def authenticate(self):
        response = self.client.post(
            f"{self.base_url}/api/v1/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
        )

        response.raise_for_status()

        data = response.json()

        self.token = data["access_token"]

        self.token_expiration = (
            time.monotonic()
            + int(data.get("expires_in", 3600))
            - 60
        )

        return self.token

    def get_token(self):
        if (
            not self.token
            or time.monotonic() >= self.token_expiration
        ):
            self.authenticate()

        return self.token

    def get(self, endpoint, params=None):
        url = f"{self.base_url}/api/v1/{endpoint}"

        headers = {
            "Authorization": f"Bearer {self.get_token()}",
            "Accept": "application/json",
        }

        response = self.client.get(
            url,
            headers=headers,
            params=params,
        )

        if response.status_code == 401:
            self.authenticate()

            headers["Authorization"] = f"Bearer {self.token}"

            response = self.client.get(
                url,
                headers=headers,
                params=params,
            )

        response.raise_for_status()

        return response.json()

    def get_item_by_barcode(self, barcode):
        items = self.get(
            "items",
            params={
                "external_id": str(barcode),
                "_match": "exact",
            },
        )

        if not items:
            return None

        return items[0]

    def get_biblio(self, biblio_id):
        return self.get(f"biblios/{int(biblio_id)}")

    def get_book_by_barcode(self, barcode):
        item = self.get_item_by_barcode(barcode)

        if item is None:
            return None

        biblio = self.get_biblio(item["biblio_id"])

        return {
            "item": item,
            "biblio": biblio,
        }

    def buscar_ejemplares(self, filtros, pagina=1, limite=50):
        import json
        return self.get("items", params={"q": json.dumps(filtros),
            "_page": pagina, "_per_page": limite})

    def close(self):
        self.client.close()

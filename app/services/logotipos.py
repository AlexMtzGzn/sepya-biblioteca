from pathlib import Path
from PIL import Image
from reportlab.lib.utils import ImageReader


DIRECTORIO_LOGOS = (
    Path(__file__).resolve().parents[1]
    / "static"
    / "img"
    / "logos"
)

LOGOTIPOS = {
    "CMV": "monteverde.png",
    "CSF": "santafe.png",
}


def obtener_logotipo(colegio):

    nombre = LOGOTIPOS.get(colegio)

    if not nombre:
        return None

    archivo = DIRECTORIO_LOGOS / nombre

    if not archivo.is_file():
        raise FileNotFoundError(
            f"No se encontro el logotipo: {nombre}"
        )

    with Image.open(archivo) as imagen:
        imagen = imagen.convert("RGBA")

        limites = imagen.getchannel("A").getbbox()

        if limites:
            imagen = imagen.crop(limites)

        return imagen


def dibujar_logotipo(pdf, colegio, x, y, ancho, alto):

    imagen = obtener_logotipo(colegio)

    if imagen is None:
        return False

    original_ancho, original_alto = imagen.size

    escala = min(
        ancho / original_ancho,
        alto / original_alto,
    )

    nuevo_ancho = original_ancho * escala
    nuevo_alto = original_alto * escala

    pdf.drawImage(
        ImageReader(imagen),
        x + (ancho - nuevo_ancho) / 2,
        y + (alto - nuevo_alto) / 2,
        width=nuevo_ancho,
        height=nuevo_alto,
        mask="auto",
    )

    return True

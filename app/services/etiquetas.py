
from io import BytesIO

from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.graphics.barcode.code128 import Code128

from app.schemas.plantilla import ConfiguracionPlantilla
from app.services.logotipos import dibujar_logotipo
from app.services.distribucion import (
    calcular_posicion,
    dimensiones_pagina,
)


COLEGIOS = {
    "CMV": "Colegio Monteverde",
    "CSF": "Colegio Santa Fe",
}


def texto_centrado(pdf, texto, x, y, ancho, fuente, tamano):

    texto = str(texto)

    if not texto:
        return

    if ancho <= 0:
        raise ValueError("Espacio insuficiente para el texto")

    while stringWidth(texto, fuente, tamano) > ancho:

        tamano -= 0.25

        if tamano < 4:
            raise ValueError(
                "Texto demasiado largo para la etiqueta"
            )

    pdf.setFont(fuente, tamano)
    pdf.drawCentredString(x, y, texto)


def dibujar_dewey(pdf, item, x, y, p):

    ancho = p.ancho * mm
    alto = p.alto * mm
    centro = x + ancho / 2

    colegio = item.get("collection_code") or ""
    ubicacion = item.get("location") or ""
    signatura = (item.get("callnumber") or "").strip()

    if not signatura:
        raise ValueError("El ejemplar no tiene signatura")

    origen = item.get("call_number_source")

    if origen and origen != "ddc":
        raise ValueError(
            "El ejemplar no utiliza clasificacion Dewey"
        )

    partes = signatura.split(maxsplit=1)

    clasificacion = partes[0]
    complemento = partes[1] if len(partes) > 1 else ""

    if p.mostrar_logo:

        logo = p.tamano_logo * mm

        if logo > min(ancho - 4 * mm, alto * 0.30):
            raise ValueError("El escudo es demasiado grande")

        dibujar_logotipo(
            pdf,
            colegio,
            centro - logo / 2,
            y + alto - logo - 2 * mm,
            logo,
            logo,
        )

    if p.fuente_principal > alto * 0.17:
        raise ValueError("Fuente principal demasiado grande")

    if p.fuente_secundaria > alto * 0.16:
        raise ValueError("Fuente secundaria demasiado grande")

    texto_centrado(
        pdf,
        clasificacion,
        centro,
        y + alto * (16 / 35),
        ancho - 4 * mm,
        "Helvetica-Bold",
        p.fuente_principal,
    )

    texto_centrado(
        pdf,
        complemento,
        centro,
        y + alto * (10 / 35),
        ancho - 4 * mm,
        "Helvetica-Bold",
        p.fuente_secundaria,
    )

    datos = []

    if p.mostrar_colegio and colegio:
        datos.append(colegio)

    if p.mostrar_ubicacion and ubicacion:
        datos.append(ubicacion)

    texto_centrado(
        pdf,
        " - ".join(datos),
        centro,
        y + alto * (3 / 35),
        ancho - 4 * mm,
        "Helvetica",
        7,
    )


def dibujar_barcode(pdf, item, x, y, p):

    ancho = p.ancho * mm
    alto = p.alto * mm
    centro = x + ancho / 2

    codigo = str(item.get("external_id") or "").strip()

    if not codigo:
        raise ValueError("El ejemplar no tiene codigo de barras")

    if not codigo.isascii() or not codigo.isprintable():
        raise ValueError("Codigo de barras no compatible")

    colegio = item.get("collection_code") or ""

    nombre = COLEGIOS.get(
        colegio,
        colegio or "Instituto SEPYA",
    )

    altura_barras = p.altura_barcode * mm
    base_barras = alto * (7 / 30)
    limite_barras = base_barras + altura_barras

    if limite_barras > alto * (17 / 30) + 0.001:
        raise ValueError("Las barras invaden el encabezado")

    if p.fuente_principal > alto * 0.12:
        raise ValueError("Fuente principal demasiado grande")

    if p.fuente_secundaria > alto * 0.08:
        raise ValueError("Fuente secundaria demasiado grande")

    inicio_texto = x + 2 * mm

    if p.mostrar_logo:

        logo = p.tamano_logo * mm

        if logo > min(ancho * 0.30, alto * (11 / 30)):
            raise ValueError("El escudo es demasiado grande")

        dibujar_logotipo(
            pdf,
            colegio,
            x + 2 * mm,
            y + alto * (17 / 30),
            logo,
            logo,
        )

        inicio_texto += logo + 2 * mm

    if p.mostrar_colegio:

        espacio = x + ancho - 2 * mm - inicio_texto

        texto_centrado(
            pdf,
            nombre,
            inicio_texto + espacio / 2,
            y + alto * (24 / 30),
            espacio,
            "Helvetica-Bold",
            p.fuente_principal,
        )

    barcode = Code128(
        codigo,
        barHeight=altura_barras,
        barWidth=p.ancho_barra * mm,
        quiet=True,
        humanReadable=False,
    )

    if barcode.width > ancho - 4 * mm:
        raise ValueError("El codigo no cabe en la etiqueta")

    barcode.drawOn(
        pdf,
        x + (ancho - barcode.width) / 2,
        y + base_barras,
    )

    texto_centrado(
        pdf,
        codigo,
        centro,
        y + alto * (4 / 30),
        ancho - 4 * mm,
        "Helvetica-Bold",
        p.fuente_principal,
    )

    pie = "Biblioteca Instituto SEPYA"

    if p.mostrar_ubicacion and item.get("location"):
        pie += " - " + item["location"]

    texto_centrado(
        pdf,
        pie,
        centro,
        y + alto * (1 / 30),
        ancho - 4 * mm,
        "Helvetica",
        p.fuente_secundaria,
    )


def generar_pdf(
    items,
    plantilla: ConfiguracionPlantilla,
    posicion_inicial=1,
    guias=None,
):

    p = plantilla

    if not p.activa:
        raise ValueError("La plantilla esta desactivada")

    if not items:
        raise ValueError("No hay ejemplares para imprimir")

    if not 1 <= posicion_inicial <= p.capacidad:
        raise ValueError("Posicion inicial no valida")

    if guias is None:
        guias = p.mostrar_guias

    dibujar = (
        dibujar_dewey
        if p.tipo == "dewey"
        else dibujar_barcode
    )

    buffer = BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=dimensiones_pagina(p),
    )

    pdf.setTitle("Etiquetas - SEPYA Biblioteca")
    pdf.setAuthor("Instituto SEPYA")

    posicion = posicion_inicial

    for item in items:

        if posicion > p.capacidad:
            pdf.showPage()
            posicion = 1

        x, y = calcular_posicion(p, posicion)

        if guias:

            pdf.saveState()
            pdf.setStrokeGray(0.75)
            pdf.setLineWidth(0.3)

            pdf.rect(
                x,
                y,
                p.ancho * mm,
                p.alto * mm,
            )

            pdf.restoreState()

        dibujar(pdf, item, x, y, p)

        posicion += 1

    pdf.save()
    buffer.seek(0)

    return buffer

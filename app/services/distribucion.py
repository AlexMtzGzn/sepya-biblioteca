from reportlab.lib.units import mm

from app.schemas.plantilla import ConfiguracionPlantilla


def dimensiones_pagina(plantilla: ConfiguracionPlantilla):

    ancho, alto = plantilla.dimensiones_papel

    return ancho * mm, alto * mm


def calcular_posicion(
    plantilla: ConfiguracionPlantilla,
    posicion: int,
):

    if not 1 <= posicion <= plantilla.capacidad:
        raise ValueError("Posicion fuera de la hoja")

    indice = posicion - 1

    columna = indice % plantilla.columnas
    fila = indice // plantilla.columnas

    _, alto_papel = plantilla.dimensiones_papel

    x = (
        plantilla.margen_izquierdo
        + columna * (
            plantilla.ancho + plantilla.separacion_x
        )
    )

    y = (
        alto_papel
        - plantilla.margen_superior
        - plantilla.alto
        - fila * (
            plantilla.alto + plantilla.separacion_y
        )
    )

    return x * mm, y * mm

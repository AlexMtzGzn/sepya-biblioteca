from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.plantilla import PlantillaEtiqueta


PLANTILLAS = [
    {
        "nombre": "Dewey estandar",
        "tipo": "dewey",
        "papel": "carta",
        "ancho": 25,
        "alto": 35,
        "columnas": 7,
        "filas": 6,
        "margen_superior": 27.2,
        "margen_izquierdo": 14.45,
        "separacion_x": 2,
        "separacion_y": 3,
        "tamano_logo": 10,
        "fuente_principal": 14,
        "fuente_secundaria": 11,
        "altura_barcode": 10,
        "ancho_barra": 0.33,
        "mostrar_logo": True,
        "mostrar_colegio": True,
        "mostrar_ubicacion": True,
        "mostrar_guias": True,
        "predeterminada": True,
        "activa": True,
    },
    {
        "nombre": "Codigo de barras estandar",
        "tipo": "barcode",
        "papel": "carta",
        "ancho": 50,
        "alto": 30,
        "columnas": 4,
        "filas": 8,
        "margen_superior": 9.2,
        "margen_izquierdo": 4.95,
        "separacion_x": 2,
        "separacion_y": 3,
        "tamano_logo": 10,
        "fuente_principal": 8,
        "fuente_secundaria": 5.5,
        "altura_barcode": 10,
        "ancho_barra": 0.33,
        "mostrar_logo": True,
        "mostrar_colegio": True,
        "mostrar_ubicacion": False,
        "mostrar_guias": True,
        "predeterminada": True,
        "activa": True,
    },
]


def inicializar():

    with SessionLocal.begin() as db:

        for datos in PLANTILLAS:

            existente = db.scalar(
                select(PlantillaEtiqueta).where(
                    PlantillaEtiqueta.nombre == datos["nombre"]
                )
            )

            if existente:
                print("Ya existe:", datos["nombre"])
                continue

            plantilla = PlantillaEtiqueta(**datos)

            db.add(plantilla)

            print("Creando:", datos["nombre"])

    print("Inicializacion completada.")


if __name__ == "__main__":
    inicializar()

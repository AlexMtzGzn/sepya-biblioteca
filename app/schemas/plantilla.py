from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ConfiguracionPlantilla(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
        allow_inf_nan=False,
    )

    nombre: str = Field(min_length=1, max_length=100)

    tipo: Literal["dewey", "barcode"]
    papel: Literal["carta", "a4", "rollo"]

    ancho: float = Field(ge=15, le=150)
    alto: float = Field(ge=15, le=150)

    columnas: int = Field(ge=1, le=20)
    filas: int = Field(ge=1, le=30)

    margen_superior: float = Field(ge=0, le=50)
    margen_izquierdo: float = Field(ge=0, le=50)

    separacion_x: float = Field(ge=0, le=20)
    separacion_y: float = Field(ge=0, le=20)

    tamano_logo: float = Field(ge=3, le=40)

    fuente_principal: float = Field(ge=4, le=40)
    fuente_secundaria: float = Field(ge=4, le=30)

    altura_barcode: float = Field(ge=5, le=60)
    ancho_barra: float = Field(ge=0.25, le=0.60)

    mostrar_logo: bool = True
    mostrar_colegio: bool = True
    mostrar_ubicacion: bool = True
    mostrar_guias: bool = True

    predeterminada: bool = False
    activa: bool = True

    @property
    def capacidad(self):
        return self.columnas * self.filas

    @property
    def dimensiones_papel(self):

        if self.papel == "carta":
            return 215.9, 279.4

        if self.papel == "a4":
            return 210, 297

        return self.ancho, self.alto

    @model_validator(mode="after")
    def validar_distribucion(self):

        ancho_papel, alto_papel = self.dimensiones_papel

        if self.papel == "rollo":

            if self.columnas != 1 or self.filas != 1:
                raise ValueError(
                    "El rollo debe tener una etiqueta por pagina"
                )

            if self.margen_superior or self.margen_izquierdo:
                raise ValueError(
                    "El rollo requiere margenes de hoja en cero"
                )

        ancho_ocupado = (
            self.margen_izquierdo
            + self.columnas * self.ancho
            + (self.columnas - 1) * self.separacion_x
        )

        alto_ocupado = (
            self.margen_superior
            + self.filas * self.alto
            + (self.filas - 1) * self.separacion_y
        )

        if ancho_ocupado > ancho_papel + 0.001:
            raise ValueError(
                "Las etiquetas exceden el ancho del papel"
            )

        if alto_ocupado > alto_papel + 0.001:
            raise ValueError(
                "Las etiquetas exceden el alto del papel"
            )

        if self.mostrar_logo:
            if self.tamano_logo > min(self.ancho, self.alto):
                raise ValueError(
                    "El logotipo excede las dimensiones de la etiqueta"
                )

        if self.tipo == "barcode":
            if self.altura_barcode >= self.alto:
                raise ValueError(
                    "El codigo de barras excede el espacio disponible"
                )

        return self

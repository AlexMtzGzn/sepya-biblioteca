from fastapi import HTTPException

UBICACIONES = {"CMV": frozenset({"PRE", "ELE", "HS"}), "CSF": frozenset({"HS"})}


def validar_filtros(colegio="", ubicacion=""):
    if colegio and colegio not in UBICACIONES:
        raise HTTPException(422, "Colegio no valido")
    if ubicacion and ubicacion not in {"PRE", "ELE", "HS"}:
        raise HTTPException(422, "Ubicacion no valida")
    if colegio and ubicacion and ubicacion not in UBICACIONES[colegio]:
        raise HTTPException(422, "Ubicacion no permitida para el colegio")
    return "HS" if colegio == "CSF" else ubicacion

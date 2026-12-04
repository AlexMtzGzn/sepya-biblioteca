import re
import unicodedata


def normalizar_dewey(valor):
    if not isinstance(valor, str):
        return None
    valor = valor.strip().replace('/', '').replace("'", '')
    return valor if re.fullmatch(r"[0-9]{3}(?:\.[0-9]+)?", valor) else None


def recomendar(marc):
    if not isinstance(marc, dict) or not isinstance(marc.get("fields"), list):
        raise ValueError("Formato MARC-in-JSON no reconocido")
    opciones = {}
    autor = None
    for campo in marc["fields"]:
        if not isinstance(campo, dict):
            continue
        for etiqueta in ("100", "082"):
            dato = campo.get(etiqueta)
            if not isinstance(dato, dict):
                continue
            sub = dato.get("subfields", [])
            if etiqueta == "100" and not autor:
                autor = next((s["a"] for s in sub if "a" in s), None)
            if etiqueta == "082":
                edicion = next((s["2"] for s in sub if "2" in s), None)
                for s in sub:
                    original = s.get("a")
                    codigo = normalizar_dewey(original)
                    if codigo:
                        opciones.setdefault(codigo, {"dewey": codigo, "evidencias": []})["evidencias"].append({"fuente": "Koha MARC21 082$a", "original": original, "edicion": edicion})
    complemento = None
    if isinstance(autor, str) and "," in autor:
        apellido = autor.split(",", 1)[0]
        letras = re.sub(r"[^A-Z]", "", unicodedata.normalize("NFKD", apellido).upper())
        complemento = letras[:3] if len(letras) >= 3 else None
    for opcion in opciones.values():
        opcion["signatura_propuesta"] = opcion["dewey"] + " " + complemento if complemento else None
    return {"opciones": list(opciones.values()), "autor_marc": autor, "complemento_propuesto": complemento, "estado": "sin_evidencia" if not opciones else "conflicto" if len(opciones) > 1 else "revisar_propuesta"}

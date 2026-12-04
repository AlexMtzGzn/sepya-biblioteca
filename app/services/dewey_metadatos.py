import re

def campos(marc, tag, code):
    return [s[code] for f in marc.get("fields", []) if isinstance(f, dict) for d in [f.get(tag)] if isinstance(d, dict) for s in d.get("subfields", []) if isinstance(s, dict) and isinstance(s.get(code), str)]

def isbn13(value):
    v=re.sub(r"[ -]", "", value.split("(")[0].strip()).upper()
    if re.fullmatch(r"[0-9]{9}[0-9X]", v):
        if sum((10-i)*(10 if x=="X" else int(x)) for i,x in enumerate(v))%11: return None
        v="978"+v[:9]
        return v+str((-sum(int(x)*(1 if i%2==0 else 3) for i,x in enumerate(v)))%10)
    if re.fullmatch(r"97[89][0-9]{10}",v) and sum(int(x)*(1 if i%2==0 else 3) for i,x in enumerate(v))%10==0: return v
    return None

def metadatos(marc):
    return {"isbn_originales":campos(marc,"020","a"),"isbn13":sorted({n for v in campos(marc,"020","a") if (n:=isbn13(v))}),"titulo":campos(marc,"245","a"),"subtitulo":campos(marc,"245","b"),"autor":campos(marc,"100","a")+campos(marc,"110","a"),"editorial":campos(marc,"264","b")+campos(marc,"260","b"),"fecha":campos(marc,"264","c")+campos(marc,"260","c"),"materias":campos(marc,"650","a")}

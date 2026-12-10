"""Catálogo de los 42 lugares del Centro Histórico en el formato del contrato A
(docs/CONTRATOS.md), sin LLM ni embeddings: se puede usar y probar sin API key.

- tipo, duracion_min y costo_entrada_usd salen de tools/reglas_guia.py
- horario_estructurado sale de datos/horarios_centro_historico.json (revisado a mano)
- buscar_lexico(): alias, nombre exacto, parcial y errores de escritura (mitigación Clase 4)
"""
from __future__ import annotations

import difflib
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from tools import reglas_guia as R

RAIZ = Path(__file__).resolve().parent.parent
RUTA_FICHAS = RAIZ / "datos_mapa" / "fichas_atractivos_turisticos.txt"
RUTA_HORARIOS = RAIZ / "datos" / "horarios_centro_historico.json"
PARROQUIA_CENTRO = "Centro Histórico"

# IDs de las listas de la guía operativa (sección 3)
IGLESIAS = {"ATR-085", "ATR-094", "ATR-099", "ATR-092", "ATR-100", "ATR-083", "ATR-091",
            "ATR-098", "ATR-084", "ATR-081"}
MUSEOS_GRANDES = {"ATR-018", "ATR-004", "ATR-009", "ATR-211", "ATR-031"}
PLAZAS = {"ATR-148", "ATR-150", "ATR-151"}
MERCADOS = {"ATR-130", "ATR-131"}
BASILICA, PANECILLO = "ATR-051", "ATR-008"
PLAZA_SANTO_DOMINGO, PLAZA_GRANDE = "ATR-150", "ATR-148"

# Nombres populares -> ID
ALIAS = {
    "la compania": "ATR-085", "compania de jesus": "ATR-085", "iglesia de la compania": "ATR-085",
    "iglesia de la compania de jesus": "ATR-085",
    "plaza de la independencia": "ATR-148",
    "el panecillo": "ATR-008", "panecillo": "ATR-008", "la virgen del panecillo": "ATR-008",
    "la basilica": "ATR-051", "basilica": "ATR-051",
    "la catedral": "ATR-091", "catedral": "ATR-091",
    "iglesia de san francisco": "ATR-094",
    "yaku": "ATR-031", "museo yaku": "ATR-031", "museo del agua": "ATR-031",
    "el alabado": "ATR-211", "casa del alabado": "ATR-211",
}


def normalizar(txt: str) -> str:
    txt = unicodedata.normalize("NFKD", txt or "")
    return "".join(c for c in txt if not unicodedata.combining(c)).lower().strip()


def leer_fichas(ruta: Path = RUTA_FICHAS) -> list[dict]:
    """Parsea las fichas separadas por '---' (lineamientos, sección 9.1)."""
    fichas = []
    for bloque in Path(ruta).read_text(encoding="utf-8").split("---\n")[1:]:
        campos = dict(l.split(": ", 1) for l in bloque.strip().splitlines() if ": " in l)
        if "LATITUD" in campos and "Nombre" in campos:
            campos["LATITUD"], campos["LONGITUD"] = float(campos["LATITUD"]), float(campos["LONGITUD"])
            fichas.append(campos)
    return fichas


def clasificar_tipo(id_: str, nombre: str) -> str:
    n = normalizar(nombre)
    if id_ in IGLESIAS: return "iglesia"
    if id_ in MUSEOS_GRANDES: return "museo_grande"
    if id_ in PLAZAS: return "plaza"
    if id_ in MERCADOS: return "mercado"
    if id_ == BASILICA: return "basilica"
    if id_ == PANECILLO: return "panecillo"
    if "teatro" in n: return "otro"
    if "museo" in n or "centro cultural" in n or "centro de arte" in n:
        return R.TIPO_POR_DEFECTO_MUSEO
    if any(p in n for p in ("iglesia", "convento", "capilla", "catedral")): return "iglesia"
    return "otro"


@lru_cache(maxsize=1)
def _horarios() -> dict:
    return json.loads(RUTA_HORARIOS.read_text(encoding="utf-8"))["horarios"]


def candidato_desde_ficha(f: dict, interes: float | None = None) -> dict:
    """Ficha -> candidato del contrato A."""
    tipo = clasificar_tipo(f["ID"], f["Nombre"])
    h = _horarios().get(f["ID"], {})
    return {
        "id": f["ID"], "nombre": f["Nombre"], "tipo": tipo,
        "lat": f["LATITUD"], "lon": f["LONGITUD"],
        "interes": interes,
        "duracion_min": R.DURACION_MIN.get(tipo),
        "costo_entrada_usd": R.EXCEPCIONES_COSTO_USD.get(f["ID"], R.COSTO_ENTRADA_USD.get(tipo, 0.0)),
        "horario": f.get("Horario", ""),
        "horario_estructurado": h.get("horario_estructurado"),
        "direccion": f.get("Dirección", ""),
        "parroquia": f.get("Parroquia", ""),
    }


@lru_cache(maxsize=1)
def catalogo_centro() -> dict[str, dict]:
    """Los 42 lugares del Centro Histórico (los únicos que entran a un itinerario a pie)."""
    return {f["ID"]: candidato_desde_ficha(f) for f in leer_fichas() if f.get("Parroquia") == PARROQUIA_CENTRO}


def buscar_lexico(consulta: str, fichas: list[dict] | None = None) -> dict:
    """Sin embeddings. Devuelve {"estado": "ok"|"ambiguo"|"sin_coincidencia", ...}."""
    fichas = fichas if fichas is not None else leer_fichas()
    por_id = {f["ID"]: f for f in fichas}
    q = normalizar(consulta)
    if not q:
        return {"estado": "sin_coincidencia"}
    if consulta in por_id:
        return {"estado": "ok", "ficha": por_id[consulta], "metodo": "id"}
    if q in ALIAS:
        return {"estado": "ok", "ficha": por_id[ALIAS[q]], "metodo": "alias"}
    exactos = [f for f in fichas if normalizar(f["Nombre"]) == q]
    if exactos:
        return {"estado": "ok", "ficha": exactos[0], "metodo": "nombre exacto"}
    contiene = [f for f in fichas if q in normalizar(f["Nombre"])]
    if len(contiene) == 1:
        return {"estado": "ok", "ficha": contiene[0], "metodo": "nombre parcial"}
    if len(contiene) > 1:
        return {"estado": "ambiguo", "opciones": [f["Nombre"] for f in contiene], "metodo": "nombre parcial"}
    nombres = {normalizar(f["Nombre"]): f for f in fichas}
    cerca = difflib.get_close_matches(q, list(nombres), n=1, cutoff=0.88)
    if cerca:
        return {"estado": "ok", "ficha": nombres[cerca[0]], "metodo": "corrección ortográfica"}
    return {"estado": "sin_coincidencia"}

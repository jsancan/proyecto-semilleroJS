"""Colección Chroma #2: lugares (un chunk por ficha, coordenadas en la METADATA)."""
from __future__ import annotations

import json
from pathlib import Path

from tools.catalogo import RUTA_FICHAS, clasificar_tipo, leer_fichas as _leer_fichas, _horarios

RAIZ = Path(__file__).resolve().parent.parent
PERSIST_DIR = str(RAIZ / "chroma_db" / "lugares")
COLECCION = "lugares"
TOP_K = 5


def leer_fichas(ruta: Path = RUTA_FICHAS) -> list[dict]:
    """Parsea las fichas separadas por '---' (campos 'Clave: valor')."""
    return _leer_fichas(ruta)


def texto_para_embedding(f: dict) -> str:
    """Nombre + Categoría + Parroquia + Descripción. Las coordenadas NO se embeben."""
    return (f"Nombre: {f['Nombre']}\nCategoría: {f.get('Categoría', '')}\n"
            f"Parroquia: {f.get('Parroquia', '')}\nDescripción: {f.get('Descripción', '')}")


def metadata(f: dict) -> dict:
    """Chroma solo acepta str/int/float/bool: el horario estructurado va como JSON en texto."""
    h = _horarios().get(f["ID"], {}).get("horario_estructurado")
    return {"id": f["ID"], "nombre": f["Nombre"], "parroquia": f.get("Parroquia", ""),
            "lat": f["LATITUD"], "lon": f["LONGITUD"], "horario": f.get("Horario", ""),
            "mascotas": f.get("Admite mascotas", ""), "direccion": f.get("Dirección", ""),
            "tipo": clasificar_tipo(f["ID"], f["Nombre"]),
            "horario_estructurado": json.dumps(h, ensure_ascii=False)}


def crear_vectorstore(reiniciar: bool = False):
    """Chroma con coseno, persistido en disco."""
    from langchain_chroma import Chroma
    from modelos import embeddings

    fichas = leer_fichas()
    vs = Chroma(collection_name=COLECCION, embedding_function=embeddings, persist_directory=PERSIST_DIR,
                collection_metadata={"hnsw:space": "cosine"})
    if reiniciar or vs._collection.count() != len(fichas):
        if vs._collection.count():
            vs.delete_collection()
            vs = Chroma(collection_name=COLECCION, embedding_function=embeddings, persist_directory=PERSIST_DIR,
                        collection_metadata={"hnsw:space": "cosine"})
        from embeddings.lotes import agregar_en_lotes
        agregar_en_lotes(vs, [texto_para_embedding(f) for f in fichas], [metadata(f) for f in fichas])
    return vs

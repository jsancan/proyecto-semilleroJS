"""Colección Chroma #1: normativa (chunk por sección numerada)."""
from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_BASE = RAIZ / "base_conocimiento"
PERSIST_DIR = str(RAIZ / "chroma_db" / "normativa")
COLECCION = "normativa"
TOP_K = 3  # comparación de 1, 2, 3 y 5 en notebooks/02_rag_normativa.ipynb

NOMBRE_DOC = {
    "01_Guia_Operativa_Visitas_Centro_Historico.txt": "Guía Operativa",
    "02_Recomendaciones_al_Visitante.txt": "Recomendaciones al Visitante",
}


def dividir_por_secciones(ruta_txt: Path) -> list[dict]:
    """Devuelve [{'texto': ..., 'metadata': {'archivo', 'documento', 'seccion', 'titulo'}}].
    Al texto se le antepone "[Documento — sección N]" para que el LLM pueda citarla."""
    ruta_txt = Path(ruta_txt)
    texto = ruta_txt.read_text(encoding="utf-8")
    cab = list(re.finditer(r"^(\d+)\.\s+(.+)$", texto, flags=re.MULTILINE))
    doc = NOMBRE_DOC.get(ruta_txt.name, ruta_txt.stem)
    chunks = []
    for i, m in enumerate(cab):
        fin = cab[i + 1].start() if i + 1 < len(cab) else len(texto)
        chunks.append({"texto": f"[{doc} — sección {m.group(1)}]\n" + texto[m.start():fin].strip(),
                       "metadata": {"archivo": ruta_txt.name, "documento": doc,
                                    "seccion": int(m.group(1)), "titulo": m.group(2).strip()}})
    return chunks


def todos_los_chunks() -> list[dict]:
    return [c for r in sorted(RUTA_BASE.glob("*.txt")) for c in dividir_por_secciones(r)]


def crear_vectorstore(reiniciar: bool = False):
    """Chroma con coseno, persistido en disco: la segunda vez no vuelve a pagar embeddings."""
    from langchain_chroma import Chroma
    from modelos import embeddings

    chunks = todos_los_chunks()
    vs = Chroma(collection_name=COLECCION, embedding_function=embeddings, persist_directory=PERSIST_DIR,
                collection_metadata={"hnsw:space": "cosine"})
    if reiniciar or vs._collection.count() != len(chunks):
        if vs._collection.count():
            vs.delete_collection()
            vs = Chroma(collection_name=COLECCION, embedding_function=embeddings, persist_directory=PERSIST_DIR,
                        collection_metadata={"hnsw:space": "cosine"})
        from embeddings.lotes import agregar_en_lotes
        agregar_en_lotes(vs, [c["texto"] for c in chunks], [c["metadata"] for c in chunks])
    return vs

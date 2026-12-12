"""Agregar textos a Chroma respetando el límite de la capa gratuita de Gemini.

La capa gratuita de gemini-embedding permite 100 solicitudes de embedding por minuto
(cada texto cuenta como una). Las 117 fichas superan ese límite si se envían juntas,
así que se envían en lotes con una pausa entre ellos y se reintenta si llega un 429.
"""
from __future__ import annotations

import re
import time

TAMANO_LOTE = 50          # textos por lote
PAUSA_SEG = 35            # pausa entre lotes: 50 textos cada ~35 s < 100 por minuto
MAX_REINTENTOS = 5


def _espera_sugerida(error: Exception, por_defecto: float = 60) -> float:
    """Lee 'retry in 25.7s' del mensaje de error de Gemini; si no está, espera 60 s."""
    m = re.search(r"retry in ([\d.]+)s", str(error))
    return float(m.group(1)) + 2 if m else por_defecto


def agregar_en_lotes(vs, textos: list[str], metadatas: list[dict],
                     tamano_lote: int = TAMANO_LOTE, pausa_seg: float = PAUSA_SEG) -> None:
    for inicio in range(0, len(textos), tamano_lote):
        fin = inicio + tamano_lote
        for intento in range(1, MAX_REINTENTOS + 1):
            try:
                vs.add_texts(textos[inicio:fin], metadatas=metadatas[inicio:fin])
                break
            except Exception as e:  # noqa: BLE001
                es_limite = "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)
                if not es_limite or intento == MAX_REINTENTOS:
                    raise
                espera = _espera_sugerida(e)
                print(f"   Límite de la capa gratuita alcanzado; espero {espera:.0f} s y reintento "
                      f"(intento {intento}/{MAX_REINTENTOS})...")
                time.sleep(espera)
        print(f"   Embebidos {min(fin, len(textos))}/{len(textos)}")
        if fin < len(textos):
            time.sleep(pausa_seg)

"""Agente 4 — Multimodal. Gemini con visión: identifica el lugar a partir de
imagenes/placa_compania_de_jesus.png y lo devuelve al orquestador (contrato C)."""
from __future__ import annotations

import base64
import json
from pathlib import Path

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool

from agentes.utilidades import leer_json

RAIZ = Path(__file__).resolve().parent.parent

PROMPT_PLACA = """Eres un guía del Centro Histórico de Quito. Mira la foto (placa o fachada) y responde SOLO un JSON:
{"lugar_identificado": "...", "texto_visible": ["línea 1", "línea 2"], "anio_inicio": 0, "anio_fin": 0,
 "estilo": "...", "confianza": "alta|media|baja"}
Usa únicamente lo que se ve en la imagen; si un dato no aparece escribe null.
Si no se reconoce ningún lugar, "lugar_identificado": null y "confianza": "baja"."""


def identificar_lugar_en_imagen(ruta_imagen: str) -> dict:
    """Devuelve el contrato C. No devuelve coordenadas: el orquestador busca el nombre
    con buscar_lugar (agente de lugares)."""
    from modelos import llm
    ruta = Path(ruta_imagen)
    if not ruta.is_absolute() and not ruta.exists():
        ruta = RAIZ / ruta_imagen
    if not ruta.exists():
        return {"lugar_identificado": None, "texto_visible": [], "confianza": "baja",
                "error": f"No se encontró la imagen '{ruta_imagen}'."}
    mime = "image/jpeg" if ruta.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    b64 = base64.b64encode(ruta.read_bytes()).decode()
    msg = HumanMessage(content=[{"type": "text", "text": PROMPT_PLACA},
                                {"type": "image_url", "image_url": f"data:{mime};base64,{b64}"}])
    datos = leer_json(llm.invoke([msg]).content) or {}
    datos.setdefault("lugar_identificado", None)
    datos.setdefault("texto_visible", [])
    datos.setdefault("confianza", "baja")
    return datos


@tool
def identificar_lugar_por_foto(ruta_imagen: str) -> str:
    """Identifica el lugar de una foto de su placa o fachada. Recibe la RUTA del archivo de imagen
    (p. ej. imagenes/placa_compania_de_jesus.png). Devuelve el nombre, el texto visible, los años,
    el estilo y la confianza. Después usa buscar_lugar con ese nombre para obtener la ficha."""
    return json.dumps(identificar_lugar_en_imagen(ruta_imagen), ensure_ascii=False)

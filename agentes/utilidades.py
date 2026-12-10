"""Utilidades compartidas por los agentes."""
import json
import re


def extraer_texto(content) -> str:
    """Gemini a veces devuelve el content como lista de bloques. Devuelve solo el texto."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content).strip()
    return str(content)


def leer_json(texto):
    """Parseo defensivo: quita ```json ... ``` y toma el primer objeto/lista JSON."""
    texto = extraer_texto(texto)
    m = re.search(r"(\{.*\}|\[.*\])", texto, flags=re.DOTALL)
    try:
        return json.loads(m.group(1)) if m else {}
    except json.JSONDecodeError:
        return {}

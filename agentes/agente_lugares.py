"""Agente 2 — Lugares y recomendación (RAG sobre fichas).
Devuelve lugar + similitud coseno + coordenadas. Desambigua si hay dos
resultados con similitud parecida; no inventa lugares que no estén en las fichas."""
from __future__ import annotations

import json
from functools import lru_cache

from langchain_core.tools import tool

from agentes.utilidades import leer_json
from embeddings.vectorstore_lugares import crear_vectorstore
from tools import reglas_guia as R
from tools.catalogo import buscar_lexico, candidato_desde_ficha, catalogo_centro, leer_fichas

UMBRAL_LUGAR = 0.55          # piso de similitud; con gemini-embedding-2 casi todo lo supera (ver README)
MAPA_EVITAR = {"museo": {"museo_grande", "museo_pequeno"}, "iglesia": {"iglesia"}, "plaza": {"plaza"},
               "mercado": {"mercado"}, "teatro": {"otro"}, "panecillo": {"panecillo"}, "basilica": {"basilica"}}
_ESTADO = {"gustos": ""}     # últimos gustos (para dar interés a un lugar agregado después)


@lru_cache(maxsize=1)
def vectorstore():
    return crear_vectorstore()


# ---------------------------------------------------------------------------
# Few Shot: entender el pedido del turista en JSON (Clase 3)
# ---------------------------------------------------------------------------
PROMPT_PREFERENCIAS = """Extrae del mensaje de un turista un JSON con estas claves:
- "gustos": frase con SOLO lo que le gusta (sin negaciones). "" si no dice.
- "evitar_tipos": lista con valores de ["iglesia","museo","plaza","mercado","teatro","panecillo","basilica"] que NO quiere.
- "punto_inicio": lugar donde está o null.
- "fecha": "YYYY-MM-DD" o el día de la semana, o null.
- "hora_inicio": "HH:MM" o null.
- "minutos_disponibles": entero o null.
- "lugares_pedidos": lista de lugares que pide visitar sí o sí.
- "movilidad_reducida": true/false.
- "num_personas": entero o null.
Responde solo el JSON.

Ejemplo 1
Mensaje: "Estoy en la Plaza Grande, es sábado 9 am, tengo 3 horas, me gustan los museos de arte y no quiero iglesias"
JSON: {"gustos": "museos de arte", "evitar_tipos": ["iglesia","basilica"], "punto_inicio": "Plaza Grande", "fecha": "sábado", "hora_inicio": "09:00", "minutos_disponibles": 180, "lugares_pedidos": [], "movilidad_reducida": false, "num_personas": null}

Ejemplo 2
Mensaje: "Somos 3, vamos en silla de ruedas, queremos ver El Panecillo y comer hornado, empezamos 14:00 desde Santo Domingo por 2 horas el 2026-12-14"
JSON: {"gustos": "miradores y comida típica, hornado", "evitar_tipos": [], "punto_inicio": "Plaza de Santo Domingo", "fecha": "2026-12-14", "hora_inicio": "14:00", "minutos_disponibles": 120, "lugares_pedidos": ["El Panecillo"], "movilidad_reducida": true, "num_personas": 3}

Ejemplo 3
Mensaje: "me encanta la música y la arquitectura republicana, nada de mercados"
JSON: {"gustos": "música y arquitectura republicana", "evitar_tipos": ["mercado"], "punto_inicio": null, "fecha": null, "hora_inicio": null, "minutos_disponibles": null, "lugares_pedidos": [], "movilidad_reducida": false, "num_personas": null}
"""


def extraer_preferencias(mensaje: str) -> dict:
    from modelos import llm
    r = llm.invoke([{"role": "system", "content": PROMPT_PREFERENCIAS},
                    {"role": "user", "content": f'Mensaje: "{mensaje}"\nJSON:'}])
    return leer_json(r.content)


# ---------------------------------------------------------------------------
# Interés = similitud coseno (Guía, sección 5)
# ---------------------------------------------------------------------------
def calcular_intereses(gustos: str) -> dict[str, float]:
    """Similitud coseno (1 - distancia) entre los gustos y CADA lugar del Centro Histórico."""
    n = len(catalogo_centro())
    res = vectorstore().similarity_search_with_score(gustos, k=n, filter={"parroquia": "Centro Histórico"})
    return {d.metadata["id"]: round(1 - dist, 4) for d, dist in res}


def recomendar(gustos: str, evitar_tipos=(), n: int = 15) -> list[dict]:
    """Candidatos del contrato A, ordenados por interés, sin los tipos a evitar ni los < 0,35.
    Los mercados (almuerzo, Guía §6) se incluyen siempre con su interés real, aunque no estén
    entre los n primeros; si no, la tool los agregaría con interés 0."""
    evitar = set().union(*(MAPA_EVITAR.get(t, set()) for t in evitar_tipos)) if evitar_tipos else set()
    cat = catalogo_centro()
    out = []
    for lid, s in sorted(calcular_intereses(gustos).items(), key=lambda x: -x[1]):
        c = cat[lid]
        if c["tipo"] in evitar or s < R.UMBRAL_INTERES:
            continue
        out.append({**c, "interes": s})
    top = out[:n]
    top += [c for c in out[n:] if c["tipo"] == "mercado"]
    return top


# ---------------------------------------------------------------------------
# Buscar un lugar por nombre, con desambiguación
# ---------------------------------------------------------------------------
def buscar_lugar_ficha(consulta: str, gustos: str | None = None) -> dict:
    """{"estado": "ok"|"ambiguo"|"no_encontrado", ...}. Primero léxico (alias, nombre,
    parcial, errores de escritura); si no, semántico con umbral y margen de ambigüedad."""
    r = buscar_lexico(consulta)
    if r["estado"] == "ambiguo":
        return r
    if r["estado"] == "ok":
        ficha, metodo, sim = r["ficha"], r["metodo"], None
    else:
        res = [(d, 1 - dist) for d, dist in vectorstore().similarity_search_with_score(consulta, k=3)]
        (d1, s1) = res[0]
        if s1 < UMBRAL_LUGAR:
            return {"estado": "no_encontrado", "mas_parecido": d1.metadata["nombre"], "similitud": round(s1, 3)}
        # Con gemini-embedding-2 todo sale con similitud ~0,6-0,75, así que un umbral no basta para
        # saber si el lugar existe ("Museo de Cera" salía como ambiguo). El LLM verifica los 3 primeros.
        veredicto = verificar_coincidencia(consulta, [d.metadata["nombre"] for d, _ in res])
        if not veredicto:
            return {"estado": "no_encontrado", "mas_parecido": d1.metadata["nombre"], "similitud": round(s1, 3),
                    "metodo": "semántica + verificación LLM"}
        if len(veredicto) > 1:
            return {"estado": "ambiguo", "opciones": veredicto, "metodo": "semántica + verificación LLM"}
        d1, s1 = next((d, s) for d, s in res if d.metadata["nombre"] == veredicto[0])
        ficha = next(f for f in leer_fichas() if f["ID"] == d1.metadata["id"])
        metodo, sim = "semántica + verificación LLM", round(s1, 3)
    cand = catalogo_centro().get(ficha["ID"]) or candidato_desde_ficha(ficha)
    cand = {k: v for k, v in cand.items() if k != "horario_estructurado"}
    g = gustos or _ESTADO["gustos"]
    if g and ficha.get("Parroquia") == "Centro Histórico":
        cand["interes"] = max(calcular_intereses(g).get(ficha["ID"], 0.0), 0.0)
    out = {"estado": "ok", "lugar": cand, "metodo": metodo}
    if sim is not None:
        out["similitud"] = sim
    if ficha.get("Parroquia") != "Centro Histórico":
        out["aviso"] = "Está fuera del Centro Histórico: no entra en un itinerario a pie."
    return out


PROMPT_VERIFICAR = """Un turista escribió el nombre de un lugar. Decide a cuáles de los CANDIDATOS (fichas
reales del geoportal) se refiere. Responde SOLO un JSON: {"coincidencias": ["nombre exacto", ...]}.
- Lista vacía si se refiere a un lugar que NO es ninguno de los candidatos (otro tipo de sitio, otro nombre).
- Varios nombres solo si la consulta realmente podría ser cualquiera de ellos.

Consulta: "Hotel Plaza Grande" | CANDIDATOS: ["Plaza Grande", "Plaza de Santa Clara"]
JSON: {"coincidencias": []}

Consulta: "la virgen del cerro" | CANDIDATOS: ["Monumento Virgen de El Panecillo", "Basílica del Voto Nacional"]
JSON: {"coincidencias": ["Monumento Virgen de El Panecillo"]}

Consulta: "museo de la casa de Sucre" | CANDIDATOS: ["Museo de La Defensa Casa de Sucre", "Museo de La Ciudad"]
JSON: {"coincidencias": ["Museo de La Defensa Casa de Sucre"]}
"""


def verificar_coincidencia(consulta: str, candidatos: list[str]) -> list[str]:
    """Few Shot: el LLM dice a cuáles candidatos se refiere la consulta (lista vacía = ninguno)."""
    from modelos import llm
    r = leer_json(llm.invoke([{"role": "system", "content": PROMPT_VERIFICAR},
                              {"role": "user", "content": f'Consulta: "{consulta}" | CANDIDATOS: {json.dumps(candidatos, ensure_ascii=False)}\nJSON:'}]).content)
    return [c for c in (r.get("coincidencias") or []) if c in candidatos]


@tool
def recomendar_lugares(pedido_turista: str) -> str:
    """Recomienda lugares del Centro Histórico según los gustos del turista. Recibe el mensaje del
    turista TAL CUAL (con lo que le gusta y lo que NO). Devuelve los datos extraídos del pedido
    y los candidatos con su interés (similitud coseno), listos para planificar_itinerario."""
    prefs = extraer_preferencias(pedido_turista)
    gustos = prefs.get("gustos") or pedido_turista
    _ESTADO["gustos"] = gustos
    cands = recomendar(gustos, prefs.get("evitar_tipos") or [])
    return json.dumps({"pedido": prefs,
                       "candidatos": [{"id": c["id"], "nombre": c["nombre"], "interes": c["interes"]} for c in cands],
                       "nota": "" if cands else "Ningún lugar supera el interés 0,35."}, ensure_ascii=False)


@tool
def buscar_lugar(nombre: str) -> str:
    """Busca un lugar por su nombre (o nombre popular) en las fichas del geoportal. Devuelve la ficha
    como candidato (id, coordenadas, horario, tipo, duración, costo e interés según los gustos del
    turista), o estado 'ambiguo' con las opciones, o 'no_encontrado'."""
    return json.dumps(buscar_lugar_ficha(nombre), ensure_ascii=False)


# ---------------------------------------------------------------------------
# Few Shot: horario en texto libre -> JSON (se compara con datos/horarios_centro_historico.json)
# ---------------------------------------------------------------------------
PROMPT_HORARIO = """Convierte el horario de un lugar turístico a JSON con las claves "lunes","martes",
"miércoles","jueves","viernes","sábado","domingo". Cada día es una lista de franjas ["HH:MM","HH:MM"];
[] si está cerrado; 24 horas = [["00:00","24:00"]]. Si depende de eventos, funciones, reservas o
solo misas, responde null. Ignora feriados y "último ingreso". Responde solo el JSON.

Horario: "Martes a Domingo 09:00 a 16:00"
JSON: {"lunes": [], "martes": [["09:00","16:00"]], "miércoles": [["09:00","16:00"]], "jueves": [["09:00","16:00"]], "viernes": [["09:00","16:00"]], "sábado": [["09:00","16:00"]], "domingo": [["09:00","16:00"]]}

Horario: "De lunes a sábado de: 09h00 a 13h00, 14h00 a 17h00. Domingo de: 09h00 a 13h00."
JSON: {"lunes": [["09:00","13:00"],["14:00","17:00"]], "martes": [["09:00","13:00"],["14:00","17:00"]], "miércoles": [["09:00","13:00"],["14:00","17:00"]], "jueves": [["09:00","13:00"],["14:00","17:00"]], "viernes": [["09:00","13:00"],["14:00","17:00"]], "sábado": [["09:00","13:00"],["14:00","17:00"]], "domingo": [["09:00","13:00"]]}

Horario: "Varían dependiendo de la función a presentarse"
JSON: null
"""


def horario_a_json(texto: str):
    from modelos import llm
    from agentes.utilidades import extraer_texto
    r = extraer_texto(llm.invoke([{"role": "system", "content": PROMPT_HORARIO},
                                  {"role": "user", "content": f'Horario: "{texto}"\nJSON:'}]).content)
    return None if r.strip().lower().startswith("null") else leer_json(r)


def crear_agente_lugares():
    """Devuelve las tools que usa el orquestador."""
    return [recomendar_lugares, buscar_lugar]

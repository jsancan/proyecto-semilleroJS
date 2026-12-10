"""@tool de rutas. Firma exigida por el enunciado (sección 3), con parámetros opcionales extra.

planificar() hace el trabajo y devuelve el resultado B de docs/CONTRATOS.md (con
ruta_coordenadas). La @tool devuelve ese JSON SIN ruta_coordenadas, porque son cientos de
puntos que el LLM no necesita (el mapa ya se dibuja aquí) y costarían miles de tokens.
"""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import tool

from tools import reglas_guia as R
from tools.catalogo import (PLAZA_SANTO_DOMINGO, buscar_lexico, candidato_desde_ficha,
                            catalogo_centro, normalizar)
from tools.dijkstra import cargar_grafo, camino_coordenadas, matriz_tiempos
from tools.orienteering import (a_hhmm, a_min, dia_de_semana, franjas, fuerza_bruta,
                                heuristica_voraz)

RAIZ = Path(__file__).resolve().parent.parent
RUTA_MAPA = RAIZ / "salidas" / "mapa_itinerario.html"
TOP_N = 10                                   # candidatos para la fuerza bruta (enunciado: 8-10)
_ULTIMO = {}                                 # itinerario anterior, para explicar los cambios


def _error(faltantes, mensaje):
    return {"ok": False, "faltantes": faltantes, "mensaje": mensaje}


def _normalizar_candidato(c: dict) -> dict | None:
    """Completa un candidato del contrato A con el catálogo (por id o nombre)."""
    cat = catalogo_centro()
    base = cat.get(c.get("id", ""))
    if base is None and c.get("nombre"):
        r = buscar_lexico(c["nombre"])
        if r["estado"] == "ok":
            base = cat.get(r["ficha"]["ID"]) or candidato_desde_ficha(r["ficha"])
    out = {**(base or {}), **{k: v for k, v in c.items() if v is not None}}
    if "lat" not in out or "lon" not in out or "nombre" not in out:
        return None
    out.setdefault("id", out["nombre"])
    out.setdefault("tipo", "otro")
    out["interes"] = float(out.get("interes") or 0.0)
    if out.get("duracion_min") is None:
        out["duracion_min"] = R.DURACION_MIN.get(out["tipo"])
    if out.get("costo_entrada_usd") is None:
        out["costo_entrada_usd"] = R.COSTO_ENTRADA_USD.get(out["tipo"], 0.0)
    if isinstance(out.get("horario_estructurado"), str):           # viene de la metadata de Chroma
        out["horario_estructurado"] = json.loads(out["horario_estructurado"] or "null")
    return out


def planificar(inicio: dict, candidatos: list[dict], hora_inicio: str, minutos_disponibles: int,
               fecha: str, lugares_pedidos: list[str] = (), movilidad_reducida: bool = False,
               llueve: bool = False, metodo: str = "fuerza_bruta", dibujar_mapa: bool = True) -> dict:
    # --- SISTEMA DE CONTROL: datos obligatorios ---
    faltan = []
    if not isinstance(inicio, dict) or not (inicio.get("nombre") or inicio.get("lat") is not None):
        faltan.append("inicio")
    if not hora_inicio: faltan.append("hora_inicio")
    if not minutos_disponibles or int(minutos_disponibles) <= 0: faltan.append("minutos_disponibles")
    if not fecha: faltan.append("fecha")
    if not candidatos: faltan.append("candidatos")
    if faltan:
        return _error(faltan, "Faltan datos para calcular la ruta: " + ", ".join(faltan) + ".")
    try:
        dia = dia_de_semana(fecha)
        h0 = a_min(hora_inicio)
    except Exception as e:  # noqa: BLE001
        return _error(["fecha" if "fecha" in str(e) else "hora_inicio"], str(e))
    minutos = int(minutos_disponibles)
    hfin = h0 + minutos

    if inicio.get("lat") is None or inicio.get("lon") is None:
        r = buscar_lexico(inicio["nombre"])
        if r["estado"] != "ok":
            return _error(["inicio"], f"No pude ubicar el punto de inicio '{inicio['nombre']}' ({r['estado']}).")
        inicio = {"nombre": r["ficha"]["Nombre"], "lat": r["ficha"]["LATITUD"], "lon": r["ficha"]["LONGITUD"]}

    avisos, descartados, no_encontrados = [], [], []
    cands = {}
    for c in candidatos:
        n = _normalizar_candidato(c)
        if n is None:
            no_encontrados.append(c.get("nombre") or c.get("id"))
        elif normalizar(n["nombre"]) != normalizar(inicio.get("nombre", "")):
            cands[n["id"]] = n
    pedidos = []
    for p in lugares_pedidos or []:
        n = _normalizar_candidato({"id": p} if p in catalogo_centro() else {"nombre": p})
        if n is None:
            no_encontrados.append(p)
            continue
        cands.setdefault(n["id"], n)
        pedidos.append(n["id"])

    requiere_almuerzo = min(hfin, a_min(R.ALMUERZO_HASTA)) - max(h0, a_min(R.ALMUERZO_DESDE)) >= R.ALMUERZO_MIN
    if requiere_almuerzo:                       # los mercados siempre son opción de almuerzo
        for m in (x for x in catalogo_centro().values() if x["tipo"] == "mercado"):
            if m["id"] not in cands:
                cands[m["id"]] = {**m, "interes": 0.0}
    if llueve:
        avisos.append("Llueve: se redujo a la mitad el interés de plazas y El Panecillo.")
        for c in cands.values():
            if c["tipo"] in ("plaza", "panecillo"):
                c["interes"] = round(c["interes"] * 0.5, 4)
    if movilidad_reducida:
        avisos.append("Movilidad reducida: se evitan La Ronda y las calles de San Juan (Recomendaciones, sección 6).")

    # --- filtrado previo con motivo ---
    elegibles = []
    for c in cands.values():
        motivo = None
        if movilidad_reducida and "san juan" in normalizar(c.get("direccion", "")):
            motivo = "subida a San Juan (movilidad reducida)"
        elif c["interes"] < R.UMBRAL_INTERES and c["tipo"] != "mercado" and c["id"] not in pedidos:
            motivo = "interes menor a 0.35"
        elif c.get("duracion_min") is None:
            motivo = "sin duración en la guía (tipo otro)"
        elif c.get("horario_estructurado") is None:
            motivo = "horario desconocido o no programable"
        elif not franjas(c, dia):
            motivo = "cerrado el día de la visita"
        elif not any(max(a, h0) + c["duracion_min"] <= min(b, hfin) for a, b in franjas(c, dia)):
            motivo = "cerrado en la ventana de tiempo"
        if motivo:
            descartados.append({"id": c["id"], "nombre": c["nombre"], "motivo": motivo})
            if c["id"] in pedidos:
                avisos.append(f"{c['nombre']} no se puede programar: {motivo}.")
                pedidos.remove(c["id"])
        else:
            elegibles.append(c)

    elegibles.sort(key=lambda c: c["interes"], reverse=True)
    sel = [c for c in elegibles if c["tipo"] != "mercado"][:TOP_N]
    sel += [c for c in elegibles if (c["tipo"] == "mercado" or c["id"] in pedidos) and c not in sel]
    for c in elegibles:
        if c not in sel:
            descartados.append({"id": c["id"], "nombre": c["nombre"], "motivo": "no cabe en el tiempo"})

    # --- matriz de tiempos: inicio, candidatos y (si hace falta) base del taxi ---
    G = cargar_grafo(movilidad_reducida)
    puntos = [(inicio["lat"], inicio["lon"])] + [(c["lat"], c["lon"]) for c in sel]
    idx_base = None
    if any(c["tipo"] == "panecillo" for c in sel):
        sd = catalogo_centro()[PLAZA_SANTO_DOMINGO]
        puntos.append((sd["lat"], sd["lon"]))
        idx_base = len(puntos) - 1
    T = matriz_tiempos(G, puntos)
    kw = dict(hora_inicio=hora_inicio, dia=dia, idx_base_taxi=idx_base)
    idx = {c["id"]: i for i, c in enumerate(sel)}

    def resolver(obl):
        f = heuristica_voraz if metodo == "voraz" else fuerza_bruta
        return f(sel, minutos, T, obligatorios=[idx[o] for o in obl], **kw)

    res = resolver(pedidos)
    quitados = []
    while not res["ok"] and pedidos:            # lo pedido no cabe: quitar el de menor interés
        peor = min(pedidos, key=lambda x: cands[x]["interes"])
        pedidos.remove(peor)
        quitados.append(cands[peor])
        res = resolver(pedidos)
    for q in quitados:
        avisos.append(f"No cabe todo lo pedido: propongo quitar {q['nombre']} (interés {q['interes']:.2f}, el menor).")
    if metodo != "voraz" and res.get("completo") is False:
        avisos.append("La fuerza bruta llegó a su límite de tiempo: se devuelve el mejor itinerario encontrado.")
    if not res["ok"]:
        return {**_error([], "No encontré un itinerario válido con esas condiciones."),
                "descartados": descartados, "avisos": avisos}

    en_plan = {sel[p["i"]]["id"] for p in res["paradas"]}
    for c in sel:
        if c["id"] not in en_plan:
            motivo = "no cabe en el tiempo"
            if c["tipo"] == "museo_grande":
                motivo = "no cabe en el tiempo o exceso de museos grandes seguidos"
            if c["tipo"] == "mercado" and requiere_almuerzo:
                motivo = "ya hay otro mercado para el almuerzo"
            descartados.append({"id": c["id"], "nombre": c["nombre"], "motivo": motivo})

    # --- salida (contrato B) ---
    paradas, tramos = [], []
    prev = (inicio["lat"], inicio["lon"])
    sd = catalogo_centro()[PLAZA_SANTO_DOMINGO]
    for k, p in enumerate(res["paradas"], 1):
        c = sel[p["i"]]
        paradas.append({"orden": k, "id": c["id"], "nombre": c["nombre"], "lat": c["lat"], "lon": c["lon"],
                        "llegada": a_hhmm(p["llegada"]), "inicio_visita": a_hhmm(p["inicio"]),
                        "salida": a_hhmm(p["salida"]), "interes": c["interes"],
                        "costo_entrada_usd": c["costo_entrada_usd"], "tipo": c["tipo"],
                        "caminata_min": round(p["caminata_min"]), "taxi_min": p["taxi_min"],
                        "almuerzo": p["almuerzo"], "horario": c.get("horario", "")})
        destino = (c["lat"], c["lon"])
        if c["tipo"] == "panecillo":
            tramos.append({"modo": "a pie", "coords": camino_coordenadas(G, prev, (sd["lat"], sd["lon"]))})
            tramos.append({"modo": "taxi", "coords": [[sd["lat"], sd["lon"]], list(destino)]})
            prev = (sd["lat"], sd["lon"])
        elif paradas[-2:-1] and paradas[-2]["tipo"] == "panecillo":
            tramos.append({"modo": "taxi", "coords": [list(prev_real), [sd["lat"], sd["lon"]]]})
            tramos.append({"modo": "a pie", "coords": camino_coordenadas(G, (sd["lat"], sd["lon"]), destino)})
        else:
            tramos.append({"modo": "a pie", "coords": camino_coordenadas(G, prev, destino)})
        prev = prev_real = destino

    ids = [p["id"] for p in paradas]
    cambios = None
    if _ULTIMO.get("ids") and _ULTIMO["ids"] != ids:
        cat = {**catalogo_centro(), **cands}
        cambios = {"agregados": [cat[i]["nombre"] for i in ids if i not in _ULTIMO["ids"]],
                   "quitados": [{"nombre": cat[i]["nombre"], "interes": cat[i].get("interes")}
                                for i in _ULTIMO["ids"] if i not in ids]}
    _ULTIMO["ids"] = ids

    resultado = {
        "ok": True, "fecha": fecha, "dia": dia, "hora_inicio": hora_inicio,
        "punto_inicio": inicio.get("nombre", "Inicio"),
        "paradas": paradas,
        "interes_total": res["interes_total"],
        "minutos_usados": round(res["minutos_usados"]),
        "hora_fin": a_hhmm(res["fin"]),
        "costo_total_entradas_usd": res["costo_total_entradas_usd"],
        "taxi_usd": res["taxi_usd"],
        "descartados": descartados,
        "avisos": avisos,
        "cambios_respecto_al_anterior": cambios,
        "no_encontrados": no_encontrados,
        "metodo": res["metodo"], "segundos": res["segundos"], "secuencias_evaluadas": res.get("evaluadas"),
        "ruta_coordenadas": [pt for t in tramos for pt in t["coords"]],
        "tramos": tramos,
    }
    if dibujar_mapa:
        from tools.mapa import dibujar_itinerario
        resultado["mapa_html"] = dibujar_itinerario(resultado, RUTA_MAPA)
    return resultado


@tool
def planificar_itinerario(inicio: dict, candidatos: list[dict], hora_inicio: str,
                          minutos_disponibles: int, fecha: str, lugares_pedidos: list[str] = [],
                          movilidad_reducida: bool = False, llueve: bool = False) -> str:
    """Elige y ordena visitas A PIE por el Centro Histórico maximizando el interés dentro del
    tiempo disponible (problema de orientación) y dibuja el mapa en salidas/mapa_itinerario.html.

    inicio: {"nombre": "Plaza Grande"} (o con "lat" y "lon").
    candidatos: [{"id","nombre","interes", ...}] tal como los devuelve recomendar_lugares.
    hora_inicio "HH:MM"; minutos_disponibles; fecha "YYYY-MM-DD" (o el día: "miércoles").
    lugares_pedidos: ids o nombres que el turista pidió sí o sí (p. ej. tras identificar una placa).
    movilidad_reducida: true si usa silla de ruedas. llueve: true si está lloviendo.
    Restricciones: horarios según el día, almuerzo 13:00-14:30 (45 min) en un mercado,
    máx. 2 museos grandes seguidos, El Panecillo en taxi.
    Devuelve: orden, llegada/salida, interés total, minutos usados, costo de entradas,
    descartados con el motivo y qué cambió respecto al itinerario anterior.
    """
    r = planificar(inicio, candidatos, hora_inicio, minutos_disponibles, fecha,
                   lugares_pedidos, movilidad_reducida, llueve)
    r.pop("ruta_coordenadas", None)
    r.pop("tramos", None)
    for p in r.get("paradas", []):
        p.pop("lat", None); p.pop("lon", None); p.pop("horario", None)
    r["descartados"] = [d for d in r.get("descartados", []) if d["motivo"] != "no cabe en el tiempo"][:10] + \
                       [d for d in r.get("descartados", []) if d["motivo"] == "no cabe en el tiempo"][:5]
    return json.dumps(r, ensure_ascii=False)

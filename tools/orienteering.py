"""Orienteering Problem: maximizar interés sin pasar del tiempo disponible.

Convención de índices de `tiempos` (matriz de minutos a pie de tools/dijkstra.py):
    0           -> punto de inicio
    1..n        -> candidatos[0..n-1]
    n+1         -> (opcional) Plaza de Santo Domingo, base del taxi a El Panecillo

Reglas de la Guía Operativa que se respetan al simular cada secuencia:
    - horario de apertura según el día; el lugar debe seguir abierto hasta terminar la visita
      (si se llega antes de que abra, se espera);
    - almuerzo: si la ventana del turista cubre 45 min entre 13:00 y 14:30, debe haber UN
      mercado que empiece entre 13:00 y 13:45 (sección 6);
    - máximo 2 museos grandes seguidos (sección 6);
    - El Panecillo: a pie hasta Santo Domingo + taxi 10 min de subida y 10 de bajada (sección 7);
    - no superar los minutos disponibles.
Sin LLM: se prueba sin API key (pruebas/test_rutas.py).
"""
from __future__ import annotations

import math
import time
import unicodedata
from datetime import datetime

from tools import reglas_guia as R

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


# ---------------------------------------------------------------------------
# Tiempo
# ---------------------------------------------------------------------------
def a_min(h: str) -> int:
    h = str(h).strip().lower().replace("h", ":").replace(".", ":")
    hh, mm = (h.split(":") + ["0"])[:2]
    return int(hh) * 60 + int(mm or 0)


def a_hhmm(m: float) -> str:
    m = int(round(m))
    return f"{m // 60:02d}:{m % 60:02d}"


def _sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).lower()


def dia_de_semana(fecha: str) -> str:
    """'2026-12-09' -> 'miércoles'. También acepta el nombre del día ('miercoles', 'Lunes')."""
    f = _sin_tildes(str(fecha).strip())
    for d in DIAS:
        if f.startswith(_sin_tildes(d)):
            return d
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return DIAS[datetime.strptime(str(fecha).strip(), fmt).weekday()]
        except ValueError:
            pass
    raise ValueError(f"fecha no válida: '{fecha}' (usa YYYY-MM-DD)")


def franjas(c: dict, dia: str) -> list[tuple[int, int]]:
    h = c.get("horario_estructurado")
    if not h:
        return []
    return [(a_min(a), a_min(b)) for a, b in h.get(dia, [])]


def inicio_visita(c: dict, dia: str, llegada: float) -> float | None:
    """Hora a la que empieza la visita (espera si llega antes de abrir) o None si está cerrado."""
    for a, b in franjas(c, dia):
        ini = max(llegada, a)
        if ini + c["duracion_min"] <= b:
            return ini
    return None


# ---------------------------------------------------------------------------
# Simulación de una secuencia
# ---------------------------------------------------------------------------
ALM_INI, ALM_FIN, ALM_MIN = a_min(R.ALMUERZO_DESDE), a_min(R.ALMUERZO_HASTA), R.ALMUERZO_MIN


class Problema:
    def __init__(self, candidatos: list[dict], minutos: int, tiempos, hora_inicio: str = "10:00",
                 dia: str = "miércoles", idx_base_taxi: int | None = None):
        self.c = candidatos
        self.T = tiempos
        self.h0 = a_min(hora_inicio)
        self.hfin = self.h0 + minutos
        self.dia = dia
        self.base = idx_base_taxi
        self.requiere_almuerzo = min(self.hfin, ALM_FIN) - max(self.h0, ALM_INI) >= ALM_MIN
        self.mercados = [i for i, c in enumerate(candidatos) if c["tipo"] == "mercado"]
        self.dur_min = min((c["duracion_min"] for c in candidatos), default=15)
        self.exacto_completo = True

    def _es_panecillo(self, i):
        return i is not None and self.c[i]["tipo"] == "panecillo"

    def traslado(self, desde: int | None, hacia: int) -> tuple[float, float]:
        """(minutos a pie, minutos en taxi). desde=None es el punto de inicio."""
        a = 0 if desde is None else desde + 1
        b = hacia + 1
        if self._es_panecillo(hacia):
            if self.base is None:
                return math.inf, 0
            return self.T[a][self.base], R.PANECILLO_TAXI_MIN
        if self._es_panecillo(desde):
            return self.T[self.base][b], R.PANECILLO_TAXI_MIN
        return self.T[a][b], 0

    def _almuerzo_posible(self, pos, t) -> bool:
        for m in self.mercados:
            if m == pos:
                continue
            pie, taxi = self.traslado(pos, m)
            ini = max(t + pie + taxi, ALM_INI)
            if ini + ALM_MIN <= min(ALM_FIN, self.hfin) and inicio_visita(self.c[m], self.dia, ini) == ini:
                return True
        return False

    def simular(self, sec: list[int], final: bool = True) -> dict | None:
        """Itinerario si `sec` cumple todas las reglas, si no None.
        final=False acepta que el almuerzo siga pendiente mientras aún sea posible."""
        t, pos, paradas = self.h0, None, []
        almorzo, seguidos = False, 0
        for i in sec:
            c = self.c[i]
            pie, taxi = self.traslado(pos, i)
            if math.isinf(pie):
                return None
            llegada = t + pie + taxi
            es_alm = False
            if c["tipo"] == "mercado" and self.requiere_almuerzo:
                if almorzo:
                    return None                          # un solo mercado-almuerzo
                ini = max(llegada, ALM_INI)
                if ini + ALM_MIN > ALM_FIN or inicio_visita(c, self.dia, ini) != ini:
                    return None
                es_alm = almorzo = True
            else:
                ini = inicio_visita(c, self.dia, llegada)
                if ini is None:
                    return None                          # cerrado a la hora de llegada
            salida = ini + c["duracion_min"]
            if salida > self.hfin:
                return None
            seguidos = seguidos + 1 if c["tipo"] == "museo_grande" else 0
            if seguidos > R.MAX_MUSEOS_GRANDES_SEGUIDOS:
                return None
            if self.requiere_almuerzo and not almorzo and not self._almuerzo_posible(i, salida):
                return None
            paradas.append({"i": i, "llegada": llegada, "inicio": ini, "salida": salida,
                            "caminata_min": pie, "taxi_min": taxi, "almuerzo": es_alm})
            t, pos = salida, i
        if final and self.requiere_almuerzo and not almorzo:
            return None
        if self._es_panecillo(pos):
            t += R.PANECILLO_TAXI_MIN                    # bajada en taxi
            if t > self.hfin:
                return None
        usa_taxi = any(self._es_panecillo(i) for i in sec)
        return {"secuencia": list(sec), "paradas": paradas, "fin": t,
                "minutos_usados": t - self.h0,
                "interes_total": round(sum(self.c[i]["interes"] for i in sec), 4),
                "costo_total_entradas_usd": round(sum(self.c[i]["costo_entrada_usd"] for i in sec), 2),
                "taxi_usd": 2 * R.PANECILLO_TAXI_USD if usa_taxi else 0.0}

    # --- Heurística voraz ---------------------------------------------------
    def voraz(self, obligatorios=()) -> dict | None:
        sec, fin = [], self.h0
        while True:
            mejor = None
            for i, c in enumerate(self.c):
                if i in sec:
                    continue
                it = self.simular(sec + [i], final=False)
                if it is None:
                    continue
                ratio = c["interes"] / max(it["fin"] - fin, 1) + (1000 if i in obligatorios else 0)
                if mejor is None or ratio > mejor[0]:
                    mejor = (ratio, i, it)
            if mejor is None:
                break
            sec.append(mejor[1])
            fin = mejor[2]["fin"]
        it = self.simular(sec, final=True)
        if it and set(obligatorios) <= set(sec):
            return it
        return None if obligatorios else it

    # --- Exacto: fuerza bruta con poda --------------------------------------
    def exacto(self, obligatorios=(), limite_seg: float = 120) -> tuple[dict | None, int]:
        n, obl = len(self.c), set(obligatorios)
        mejor, evaluadas, t0 = [None], [0], time.time()

        def dfs(sec):
            if time.time() - t0 > limite_seg:
                self.exacto_completo = False
                return
            for i in range(n):
                if i in sec:
                    continue
                nueva = sec + [i]
                evaluadas[0] += 1
                parcial = self.simular(nueva, final=False)
                if parcial is None:
                    continue                    # ninguna extensión arregla una regla rota
                it = self.simular(nueva, final=True)
                if it is not None and obl <= set(nueva):
                    b = mejor[0]
                    if b is None or (it["interes_total"], -it["minutos_usados"]) > (b["interes_total"], -b["minutos_usados"]):
                        mejor[0] = it
                if mejor[0] is not None and obl <= set(nueva):
                    # cota superior (branch & bound): ni llenando el tiempo restante con lo más
                    # interesante se supera al mejor -> no seguir
                    resto = sorted((self.c[j]["interes"] for j in range(n) if j not in nueva), reverse=True)
                    cupo = int((self.hfin - parcial["fin"]) // self.dur_min)
                    if parcial["interes_total"] + sum(resto[:cupo]) < mejor[0]["interes_total"] - 1e-9:
                        continue
                dfs(nueva)

        dfs([])
        return mejor[0], evaluadas[0]


def _resultado(it, metodo, segundos, evaluadas=None):
    if it is None:
        return {"ok": False, "metodo": metodo, "segundos": round(segundos, 4), "evaluadas": evaluadas}
    return {"ok": True, "metodo": metodo, "segundos": round(segundos, 4), "evaluadas": evaluadas, **it}


def heuristica_voraz(candidatos: list[dict], minutos: int, tiempos, **kw) -> dict:
    """Mayor interés por minuto. kw: hora_inicio, dia, idx_base_taxi, obligatorios."""
    obl = kw.pop("obligatorios", ())
    t = time.time()
    it = Problema(candidatos, minutos, tiempos, **kw).voraz(obl)
    return _resultado(it, "voraz", time.time() - t)


def fuerza_bruta(candidatos: list[dict], minutos: int, tiempos, **kw) -> dict:
    """Solución exacta (DFS con poda) sobre los candidatos dados (usar 8-10 + mercados)."""
    obl = kw.pop("obligatorios", ())
    limite = kw.pop("limite_seg", 120)
    t = time.time()
    p = Problema(candidatos, minutos, tiempos, **kw)
    it, n = p.exacto(obl, limite)
    r = _resultado(it, "fuerza_bruta", time.time() - t, n)
    r["completo"] = p.exacto_completo
    return r


def comparar(candidatos, minutos, tiempos, **kw) -> dict:
    """Ambas soluciones + tiempos de ejecución (tabla del README)."""
    v = heuristica_voraz(candidatos, minutos, tiempos, **dict(kw))
    e = fuerza_bruta(candidatos, minutos, tiempos, **dict(kw))
    return {"voraz": v, "fuerza_bruta": e,
            "brecha_interes": round((e.get("interes_total") or 0) - (v.get("interes_total") or 0), 4)}

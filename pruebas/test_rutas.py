"""Pruebas SIN API key de la tool de rutas y del registro (usan pruebas/fixtures).

Desde la raíz:  python -m pytest pruebas -q
"""
import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from tools import registrar_itinerario as reg                       # noqa: E402
from tools.catalogo import catalogo_centro, leer_fichas, buscar_lexico  # noqa: E402
from tools.orienteering import franjas, inicio_visita                # noqa: E402
from tools.planificar_itinerario import planificar, planificar_itinerario, _ULTIMO  # noqa: E402

FIX = json.loads((RAIZ / "pruebas/fixtures/candidatos_ejemplo.json").read_text(encoding="utf-8"))


def correr(fecha=None, **kw):
    _ULTIMO.clear()
    return planificar(FIX["inicio"], copy.deepcopy(FIX["candidatos"]), FIX["hora_inicio"],
                      FIX["minutos_disponibles"], fecha or FIX["fecha"], dibujar_mapa=False, **kw)


def test_datos():
    assert len(leer_fichas()) == 117
    assert len(catalogo_centro()) == 42
    assert buscar_lexico("la Compañía")["ficha"]["ID"] == "ATR-085"
    assert buscar_lexico("San Francisco")["estado"] == "ambiguo"
    assert buscar_lexico("Basilca del Boto Nacional")["ficha"]["ID"] == "ATR-051"
    assert buscar_lexico("Hotel Plaza Grande")["estado"] == "sin_coincidencia"


def test_escenario_miercoles():
    r = correr()
    assert r["ok"] and r["minutos_usados"] <= 240
    alm = [p for p in r["paradas"] if p["almuerzo"]]
    assert len(alm) == 1 and "13:00" <= alm[0]["inicio_visita"] <= "13:45"
    nombres = [p["nombre"] for p in r["paradas"]]
    assert "Teatro Bolívar" not in nombres
    assert any(d["nombre"] == "Teatro Bolívar" and d["motivo"] == "interes menor a 0.35" for d in r["descartados"])
    assert r["ruta_coordenadas"]


def test_lunes_cambia():
    mie, lun = correr(), correr(FIX["variantes"]["lunes"]["fecha"])
    assert lun["dia"] == "lunes"
    cat = catalogo_centro()
    for p in lun["paradas"]:
        assert franjas(cat[p["id"]], "lunes"), p["nombre"]


def test_fuerza_bruta_no_peor_que_voraz():
    for fecha in ("2026-12-09", "2026-12-14", "2026-12-12"):
        v = correr(fecha, metodo="voraz")
        e = correr(fecha, metodo="fuerza_bruta")
        assert e["interes_total"] >= v["interes_total"] - 1e-9


def test_reajuste_con_placa():
    _ULTIMO.clear()
    antes = correr()
    _ULTIMO["ids"] = [p["id"] for p in antes["paradas"]]
    despues = planificar(FIX["inicio"], copy.deepcopy(FIX["candidatos"]) + [{"id": "ATR-085", "interes": 0.6}],
                         FIX["hora_inicio"], FIX["minutos_disponibles"], FIX["fecha"],
                         lugares_pedidos=["ATR-085"], dibujar_mapa=False)
    assert "ATR-085" in [p["id"] for p in despues["paradas"]]
    assert despues["cambios_respecto_al_anterior"]["agregados"]


def test_panecillo_en_taxi():
    r = correr("2026-12-10", lugares_pedidos=["ATR-008"])
    p = [p for p in r["paradas"] if p["id"] == "ATR-008"][0]
    assert p["taxi_min"] == 10 and r["taxi_usd"] == 6.0


def test_movilidad_reducida():
    r = correr(lugares_pedidos=["ATR-051"], movilidad_reducida=True)
    assert "ATR-051" not in [p["id"] for p in r["paradas"]]


def test_faltan_datos():
    r = json.loads(planificar_itinerario.invoke({"inicio": {}, "candidatos": FIX["candidatos"],
                                                 "hora_inicio": "", "minutos_disponibles": 240, "fecha": ""}))
    assert r["ok"] is False and set(r["faltantes"]) == {"inicio", "hora_inicio", "fecha"}


def test_registro_control(tmp_path, monkeypatch=None):
    reg.RUTA_REGISTRO = tmp_path / "registro.txt"
    datos = {"nombre_turista": "Ana Torres", "fecha": "2026-12-16", "hora_inicio": "10:00",
             "punto_inicio": "Plaza Grande", "lugares_en_orden": ["10:05 Catedral Metropolitana de Quito"],
             "duracion_total_min": 230, "costo_total_entradas_usd": 0}
    r = reg.registrar(datos)
    assert r["registrado"] is False and r["faltantes"] == ["num_personas"]
    r = reg.registrar({**datos, "num_personas": 2})
    assert r["registrado"] and r["codigo"] == "RP-0001"

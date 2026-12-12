"""Mapa de salida con folium (lineamientos, sección 9): ruta por calles y paradas numeradas."""
from __future__ import annotations

from pathlib import Path

import folium

TILES_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
TILES_ATTR = "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors"

COLORES = {"iglesia": "#7c3aed", "basilica": "#7c3aed", "museo_grande": "#b91c1c",
           "museo_pequeno": "#ea580c", "plaza": "#15803d", "mercado": "#ca8a04",
           "panecillo": "#0e7490", "otro": "#6b7280"}


def dibujar_itinerario(resultado: dict, ruta_html: str | Path) -> str:
    """resultado = salida de tools.planificar_itinerario.planificar (contrato B)."""
    paradas = resultado["paradas"]
    centro = [paradas[0]["lat"], paradas[0]["lon"]] if paradas else [-0.2199, -78.5121]
    # Esri en vez de OpenStreetMap: OSM bloquea (403) los mapas abiertos desde archivo o srcdoc
    # porque no llevan "Referer", y CartoDB ahora pide API key. Esri World Street Map no pide clave.
    m = folium.Map(location=centro, zoom_start=16, tiles=TILES_URL, attr=TILES_ATTR)
    if resultado.get("ruta_coordenadas"):
        ini = resultado["ruta_coordenadas"][0]
        folium.Marker(ini, tooltip=f"Inicio: {resultado.get('punto_inicio', '')} ({resultado.get('hora_inicio', '')})",
                      icon=folium.Icon(color="black", icon="flag")).add_to(m)
    for t in resultado.get("tramos", []):
        if t["modo"] == "taxi":
            folium.PolyLine(t["coords"], weight=4, color="#0e7490", dash_array="8", tooltip="Taxi (10 min)").add_to(m)
        else:
            folium.PolyLine(t["coords"], weight=5, color="#1d4ed8", opacity=0.8).add_to(m)
    for p in paradas:
        gmaps = f"https://www.google.com/maps?q={p['lat']},{p['lon']}"
        popup = (f"<b>{p['orden']}. {p['nombre']}</b><br>{p['inicio_visita']}–{p['salida']}"
                 f"{' (almuerzo)' if p.get('almuerzo') else ''}<br>Ficha {p['id']} · {p['tipo']} · "
                 f"USD {p['costo_entrada_usd']:.2f}<br>Horario: {p.get('horario', '')}<br>"
                 f"<a href='{gmaps}' target='_blank'>Abrir en Google Maps</a>")
        color = COLORES.get(p["tipo"], "#1d4ed8")
        folium.Marker(
            [p["lat"], p["lon"]], tooltip=f"{p['orden']}. {p['nombre']} ({p['inicio_visita']})",
            popup=folium.Popup(popup, max_width=300),
            icon=folium.DivIcon(html=(
                f"<div style='background:{color};color:white;border-radius:50%;width:26px;height:26px;"
                f"line-height:26px;text-align:center;font-weight:bold;border:2px solid white'>{p['orden']}</div>")),
        ).add_to(m)
    Path(ruta_html).parent.mkdir(parents=True, exist_ok=True)
    m.save(str(ruta_html))
    return str(ruta_html)


def mostrar_mapa(ruta_html: str | Path | None = None, alto: int = 450):
    """Muestra el mapa dentro del notebook. Incrusta el contenido del HTML (srcdoc), así
    funciona aunque el notebook esté en otra carpeta que el archivo (IFrame daba 404)."""
    import html as _html
    from IPython.display import HTML
    if ruta_html is None:
        from tools.planificar_itinerario import RUTA_MAPA
        ruta_html = RUTA_MAPA
    ruta = Path(ruta_html)
    if not ruta.exists():
        return HTML(f"<b>No existe {ruta}. Ejecuta primero la celda que calcula el itinerario.</b>")
    contenido = _html.escape(ruta.read_text(encoding="utf-8"))
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # IPython sugiere IFrame, que es justo lo que daba 404
        return HTML(f'<iframe srcdoc="{contenido}" style="width:100%;height:{alto}px;border:0"></iframe>')

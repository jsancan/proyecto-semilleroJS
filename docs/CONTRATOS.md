# Contratos de datos entre componentes

> Propuesta del coordinador. Si alguien necesita cambiar un formato, se acuerda en el grupo y se actualiza **este archivo en el mismo commit**. Mientras no cambie, cada integrante puede trabajar contra él sin esperar a los demás.

## Convenciones
| Tema | Regla |
|---|---|
| Hora | `"HH:MM"` en 24 h (`"13:00"`) |
| Fecha | ISO `"2026-12-09"` |
| Duración | minutos (`int`) |
| Dinero | USD (`float`) |
| Coordenadas | `lat`, `lon` como `float` (en las fichas: `LATITUD`, `LONGITUD`) |
| Errores | las tools **nunca lanzan excepción** al usuario: devuelven `{"ok": false, "faltantes": [...], "mensaje": "..."}` |
| Retorno de tools | `str` con JSON (`json.dumps(..., ensure_ascii=False)`), porque así lo pide la firma del enunciado |

## Flujo
```text
Usuario ──► Orquestador ──► Lugares ──(A: candidatos)──► Rutas ──(B: itinerario)──► Mapa folium
                │                                              │
                ├──► Multimodal ──(C: lugar de la placa)───────┘ (se agrega a candidatos)
                └──► Normativa (texto con cita de sección)
                                         Rutas ──(B)──► Acción ──(D)──► registros/*.txt
```

## A. Lugares → Rutas: `candidato`
Es el formato del enunciado, ampliado con tres campos que la tool necesita (`id`, `tipo`, `costo_entrada_usd`).

| Campo | Tipo | Origen |
|---|---|---|
| `id` | str | ficha (`ATR-094`) |
| `nombre` | str | ficha |
| `tipo` | str | ver enumeración abajo |
| `lat`, `lon` | float | **metadata** del chunk (no del texto embebido) |
| `interes` | float 0–1 | similitud coseno gustos↔descripción |
| `duracion_min` | int \| null | `tools/reglas_guia.py` según `tipo` |
| `costo_entrada_usd` | float | `tools/reglas_guia.py` según `tipo`; hay excepciones por lugar (Catedral en culto = 0) |
| `horario` | str | ficha, texto original |
| `horario_estructurado` | dict *(opcional)* | ver sección "Horarios" |

`tipo` ∈ `iglesia · museo_pequeno · museo_grande · plaza · mercado · basilica · panecillo · otro`.
`inicio` tiene la forma `{"nombre","lat","lon"}`.

**Reglas:** un candidato con `interes < 0.35` no se recomienda (guía, sección 5): la tool lo descarta **antes** de usar `duracion_min`, que puede ser `null` en `tipo="otro"`.

## B. Rutas → resto: resultado de `planificar_itinerario`
```json
{
  "ok": true,
  "fecha": "2026-12-09", "hora_inicio": "10:00", "punto_inicio": "Plaza Grande",
  "paradas": [
    {"orden": 1, "id": "ATR-094", "nombre": "...", "lat": -0.22, "lon": -78.51,
     "llegada": "10:12", "salida": "10:42", "interes": 0.74, "costo_entrada_usd": 5.0,
     "tipo": "iglesia", "caminata_min": 12}
  ],
  "interes_total": 2.1,
  "minutos_usados": 235,
  "costo_total_entradas_usd": 14.0,
  "descartados": [{"id": "ATR-009", "nombre": "...", "motivo": "cerrado el día de la visita"}],
  "ruta_coordenadas": [[-0.2199, -78.5120], [-0.2205, -78.5151]],
  "metodo": "voraz"
}
```
`ruta_coordenadas` (nodos del grafo) alimenta el `PolyLine` de folium; `paradas` alimenta los marcadores numerados. Los `motivo` válidos: `cerrado el día de la visita`, `no cabe en el tiempo`, `interes menor a 0.35`, `exceso de museos grandes seguidos`, `solo en taxi`.

## C. Multimodal → Orquestador
Ver `pruebas/fixtures/lugar_placa_ejemplo.json`. Campos mínimos: `lugar_identificado`, `texto_visible`, `confianza`. El multimodal **no** devuelve coordenadas: el orquestador busca el nombre en la colección de lugares.

## D. → Acción: `registrar_itinerario(datos)`
Campos obligatorios (guía, sección 9), definidos en `tools/reglas_guia.py::CAMPOS_RESERVA`:
`nombre_turista`, `fecha`, `hora_inicio`, `punto_inicio`, `num_personas`, `lugares_en_orden`, `duracion_total_min`, `costo_total_entradas_usd`.

- Falta alguno → `{"ok": false, "registrado": false, "faltantes": ["num_personas"]}` y **no** escribe.
- Completo → agrega una línea a `registros/registro_itinerarios.txt` y devuelve `{"ok": true, "registrado": true, "codigo": "RP-0001"}`.
- Salen de B: `lugares_en_orden` (con `llegada`), `duracion_total_min` = `minutos_usados`, `costo_total_entradas_usd`. `nombre_turista` y `num_personas` los pregunta el orquestador.

## Horarios (decidido en la integración v1)
Las fichas traen horarios en texto libre y desordenado (`"Lunes a jueves de 9:30 a 18h30, Viernes de 9h30 a 17:30, ..."`, `"Varían dependiendo de la función"`, `None`). Propuesta: convertirlos **una sola vez al indexar** (LLM con Few Shot → JSON) y no en cada consulta.

```json
{"lunes": [], "martes": [["09:00","17:00"]], "miércoles": [["09:00","17:00"]],
 "jueves": [["09:00","17:00"]], "viernes": [["09:00","17:00"]],
 "sábado": [["09:00","17:00"]], "domingo": [["10:00","16:00"]]}
```
Lista vacía = cerrado; `[["00:00","24:00"]]` = 24 horas; `null` en todo el campo = horario desconocido (la tool lo avisa en vez de asumir abierto).

> ⚠️ Chroma solo acepta metadata `str/int/float/bool`: guardar el dict con `json.dumps()` y leerlo con `json.loads()`.

**Implementado:** los 42 lugares del Centro Histórico están en `datos/horarios_centro_historico.json` con este formato, revisados a mano. La tool usa esa tabla. `notebooks/03` mide cuánto acierta el LLM con Few Shot (`PROMPT_HORARIO`). El Few Shot queda como experimento y como respaldo, no como fuente de la tool.

## Cambios de la integración v1
- **A:** `tipo="otro"` también se usa para teatros. El candidato puede traer solo `{"id","interes"}`: la tool completa lo demás desde `tools/catalogo.py`.
- **B:** se agregan `dia`, `hora_fin`, `inicio_visita` (hora real de entrada si hubo espera), `taxi_min`, `almuerzo`, `taxi_usd`, `avisos`, `cambios_respecto_al_anterior`, `tramos` (a pie/taxi, para el mapa) y `mapa_html`. Hay motivos nuevos de descarte: `horario desconocido o no programable`, `cerrado en la ventana de tiempo`, `ya hay otro mercado para el almuerzo` y `subida a San Juan (movilidad reducida)`. La **@tool** devuelve B **sin** `ruta_coordenadas` ni `tramos`, que son cientos de puntos que el LLM no necesita; `planificar()` sí los devuelve.
- **planificar_itinerario** recibe, además de la firma del enunciado, estos parámetros opcionales: `lugares_pedidos`, `movilidad_reducida` y `llueve`.
- **C:** se aceptan `anio_inicio`, `anio_fin` y `estilo` además de los campos mínimos.
- **D:** la fuente de los campos es `tools/reglas_guia.py::CAMPOS_RESERVA` (`duracion_total_min`, `costo_total_entradas_usd`). `registrar_itinerario.py` ya no tiene su propia lista.

## Fixtures para trabajar en paralelo
| Archivo | Quién lo usa |
|---|---|
| `pruebas/fixtures/candidatos_ejemplo.json` | Carlos: probar Dijkstra, Orienteering y `planificar_itinerario` sin RAG. Los `interes` son **ilustrativos**, no coseno real |
| `pruebas/fixtures/lugar_placa_ejemplo.json` | Javier: salida esperada del multimodal. Tú: reajuste al agregar la Compañía de Jesús |

Variante lunes: misma lista con `fecha = 2026-12-14`; debe cambiar el itinerario.

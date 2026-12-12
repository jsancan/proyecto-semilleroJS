"""Constantes de la Guía Operativa (base_conocimiento/01_...). Fuente única de verdad
para las tools: si la guía cambia, se cambia SOLO aquí.

Las respuestas al usuario sobre reglas, precios o duraciones deben salir del agente
de Normativa (RAG); estas constantes son para que la tool CALCULE, no para contestar.
"""

# Sección 2 — velocidad de planificación a pie
VELOCIDAD_PLANA_KMH = 3.5
VELOCIDAD_PENDIENTE_KMH = 2.5

# Sección 3 — duración de la visita (minutos) por tipo de lugar
DURACION_MIN = {
    "iglesia": 30,
    "museo_pequeno": 40,
    "museo_grande": 75,
    "plaza": 15,
    "mercado": 45,
    "basilica": 60,     # con subida a las torres
    "panecillo": 45,
}

# Sección 4 — precio de entrada por tipo (USD). Excepciones por lugar (p. ej. Catedral
# en horario de culto = 0) se indican en el campo costo_entrada_usd del candidato.
COSTO_ENTRADA_USD = {
    "iglesia": 5.0,
    "museo_pequeno": 3.0,
    "museo_grande": 4.0,
    "basilica": 3.0,
    "plaza": 0.0,
    "mercado": 0.0,
    "panecillo": 0.0,
}
DESCUENTO_ESTUDIANTE_O_ADULTO_MAYOR = 0.5   # pagan la mitad
EDAD_GRATIS_MENOR_DE = 6

# Sección 5 — umbral de interés
UMBRAL_INTERES = 0.35

# Sección 6 — reglas del itinerario
ALMUERZO_DESDE = "13:00"
ALMUERZO_HASTA = "14:30"
ALMUERZO_MIN = 45
MAX_MUSEOS_GRANDES_SEGUIDOS = 2

# Sección 7 — El Panecillo
PANECILLO_TAXI_MIN = 10
PANECILLO_TAXI_USD = 3.0            # por trayecto
PANECILLO_DESDE = "Plaza de Santo Domingo"

# Sección 9 — datos obligatorios para reservar
CAMPOS_RESERVA = [
    "nombre_turista", "fecha", "hora_inicio", "punto_inicio", "num_personas",
    "lugares_en_orden", "duracion_total_min", "costo_total_entradas_usd",
]

# Excepciones de costo por lugar (decisión del equipo, ver pruebas/fixtures/candidatos_ejemplo.json):
# la Catedral se toma como "horario de culto" = gratis (sección 4).
EXCEPCIONES_COSTO_USD = {"ATR-091": 0.0}

# SUPUESTO (la guía no los nombra): los museos/centros culturales no listados en la
# sección 3 se tratan como museo pequeño; los teatros son "otro" (sin duración en la guía).
TIPO_POR_DEFECTO_MUSEO = "museo_pequeno"

# Recomendaciones al Visitante, sección 6 (accesibilidad)
CALLES_EVITAR_MOVILIDAD = ("calle de la ronda", "morales", "san juan")

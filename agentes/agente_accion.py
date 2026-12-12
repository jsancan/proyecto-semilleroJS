"""Agente 5 — Acción. Usa tools/registrar_itinerario.py con sistema de control."""
from tools.registrar_itinerario import registrar_itinerario


def crear_agente_accion():
    """Devuelve la tool de reserva que usa el orquestador."""
    return registrar_itinerario


"""
Proyecto: Ruta Patrimonial – Quito
Equipo: Fedora 2026

Archivo principal de ejecución del sistema multiagente.
"""

from config import GOOGLE_API_KEY


def verificar_configuracion():
    """Verifica que la configuración del proyecto esté disponible."""
    if not GOOGLE_API_KEY:
        raise ValueError(
            "No se encontró GOOGLE_API_KEY. Revisa el archivo .env"
        )

    print("Configuración cargada correctamente.")


def iniciar_sistema():
    """Inicializa y ejecuta el sistema Ruta Patrimonial."""

    print("=" * 55)
    print("       SISTEMA RUTA PATRIMONIAL - QUITO")
    print("=" * 55)

    verificar_configuracion()

    # Importar el orquestador cuando esté implementado
    try:
        from agentes.agente_principal import crear_agente

        agente = crear_agente()

        print("\nSistema multiagente iniciado.")
        print("Escribe 'salir' para finalizar.\n")

        thread_id = "visitante_001"

        while True:
            pregunta = input("Visitante: ").strip()

            if pregunta.lower() in ["salir", "exit", "quit"]:
                print("Gracias por utilizar Ruta Patrimonial.")
                break

            if not pregunta:
                continue

            try:
                respuesta = agente.invoke(
                    {"messages": [{"role": "user", "content": pregunta}]},
                    config={
                        "configurable": {
                            "thread_id": thread_id
                        }
                    }
                )

                from agentes.utilidades import extraer_texto
                mensaje = respuesta["messages"][-1]
                print(f"\nRuta Patrimonial: {extraer_texto(mensaje.content)}\n")

            except Exception as error:
                print(f"\nError al procesar la consulta: {error}\n")

    except ImportError:
        print(
            "\nEl orquestador todavía no está implementado."
            "\nDesarrolla agentes/agente_principal.py "
            "con la función crear_agente()."
        )


if __name__ == "__main__":
    iniciar_sistema()
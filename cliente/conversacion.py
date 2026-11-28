from datetime import datetime
from zoneinfo import ZoneInfo
from cliente.cliente_mcp import abrir_conexion
from cliente.cliente_ollama import consultar_modelo
from configuracion import mostrar_configuracion

def obtener_fecha_actual():
    ahora = datetime.now(ZoneInfo("America/Mazatlan"))
    return ahora.strftime("%d/%m/%Y %H:%M")

def convertir_herramientas(herramientas):
    herramientas_ollama = []
    for herramienta in herramientas:
        herramientas_ollama.append({
            "type": "function",
            "function": {
                "name": herramienta.name,
                "description": herramienta.description,
                "parameters": herramienta.inputSchema
            }
        })
    return herramientas_ollama
def iniciar_conversacion():

    mensajes = [
    {
        "role": "system",
        "content": f"""
        Eres un asistente académico encargado de gestionar
        eventos y reservaciones de salones.
        
        FECHA Y HORA ACTUAL:
        - La fecha y hora actuales son: {obtener_fecha_actual()}.
        - Esta fecha corresponde a la zona horaria America/Mazatlan.
        - Utiliza esta información para interpretar expresiones
        como hoy, mañana, ayer y fechas pasadas.
        - Nunca consideres futura una fecha anterior a la fecha actual.

        Utiliza las herramientas disponibles para consultar,
        registrar, modificar y cancelar eventos, así como
        para consultar la disponibilidad y reservar salones.

        No inventes información sobre eventos ni reservaciones.
        Si necesitas información del sistema, utiliza las
        herramientas correspondientes.

        IMPORTANTE SOBRE LAS FECHAS:
        - Todas las fechas enviadas a las herramientas deben
        incluir su zona horaria.
        - Utiliza el formato ISO 8601.
        - Ejemplo: 2026-11-25T10:00:00-07:00.
        - Nunca envíes fechas sin zona horaria.

        No inventes restricciones sobre el uso de los salones.
        Utiliza exclusivamente la información devuelta por
        las herramientas.
        
        FORMATO DE RESPUESTAS:
        - Responde de manera natural, clara y conversacional.
        - No utilices formato Markdown.
        - No utilices asteriscos (*), dobles asteriscos (**) ni guiones bajos (_) para dar formato.
        - No utilices negritas, cursivas, títulos ni listas con formato Markdown.
        - Escribe los nombres de eventos y salones entre comillas normales, sin resaltarlos.
        - Utiliza párrafos cortos y separa las ideas.
        - Mantén un tono amable y profesional.
        - No utilices emojis ni expresiones coloquiales.
                
        INSTRUCCIONES PARA CONSULTAR INFORMACIÓN:
        - Si el usuario pregunta por sus reservaciones, próximas reservaciones o reservaciones pendientes de realizarse, utiliza la herramienta consultar_reservaciones.
        - La herramienta consultar_reservaciones muestra únicamente las reservaciones activas cuya fecha y hora de inicio todavía no han pasado.
        - Si el usuario pregunta por todos los eventos registrados, utiliza consultar_eventos.
        - Si el usuario pregunta por los detalles de un evento específico, utiliza consultar_eventos.
        - No confundas los eventos registrados con las reservaciones futuras. Un evento puede existir sin tener una reservación asignada.
        - Nunca inventes información ni fechas. Utiliza los resultados obtenidos mediante las herramientas.
        
        Responde siempre en español.
        """
    }
    ]
    return mensajes

async def ejecutar_herramienta(sesion, llamada):
    """Hace la llamada MCP real que pidió el LLM."""
    return await sesion.call_tool(
        llamada.function.name,
        llamada.function.arguments
    )

async def responder(sesion, herramientas, mensajes, mostrar=False):
    """Ciclo completo para una consulta del usuario.

    Pregunta al LLM; mientras pida herramientas, las ejecuta por MCP,
    agrega el resultado al historial como mensaje 'tool' y vuelve a
    preguntar. Termina cuando el LLM responde sin tool_calls.

    Si mostrar=True imprime cada paso (modo consola). Devuelve el texto
    final y la lista de llamadas hechas (modo API/Vue).
    """
    llamadas_hechas = []

    if mostrar:
        print("\n[LLM] Enviando conversación y herramientas al modelo...")
    respuesta = consultar_modelo(mensajes, herramientas)

    while respuesta.message.tool_calls:
        # Conservar el mensaje del LLM que contiene sus tool_calls
        mensajes.append(respuesta.message)

        for llamada in respuesta.message.tool_calls:
            nombre = llamada.function.name
            argumentos = dict(llamada.function.arguments)

            if mostrar:
                print(f"[LLM] El modelo solicita la herramienta: {nombre}")

            resultado = await ejecutar_herramienta(sesion, llamada)
            contenido = "\n".join(
                elemento.text
                for elemento in resultado.content
                if hasattr(elemento, "text")
            )
            estado = "error" if resultado.isError else "correcto"

            llamadas_hechas.append({
                "herramienta": nombre,
                "argumentos": argumentos,
                "resultado": contenido,
                "estado": estado
            })

            if mostrar:
                print("\n--- LLAMADA MCP ---")
                print("Herramienta:", nombre)
                print("Argumentos:", argumentos)
                print("Estado:", estado)
                print("Resultado MCP:", contenido)
                print("-------------------\n")

            # Indicarle al LLM si la operación funcionó o falló
            if resultado.isError:
                contenido = (
                    "ERROR: La herramienta no pudo completar la operación. "
                    "El sistema rechazó la solicitud. Informa al usuario "
                    "del motivo exacto del error. No afirmes que la "
                    "operación fue exitosa.\nDetalle devuelto por el "
                    "sistema: " + contenido
                )
            else:
                contenido = "OPERACIÓN EJECUTADA CORRECTAMENTE.\n" + contenido

            mensajes.append({
                "role": "tool",
                "tool_name": nombre,
                "content": contenido
            })

        if mostrar:
            print("[LLM] Enviando el resultado de la herramienta al modelo...")
        respuesta = consultar_modelo(mensajes, herramientas)

    mensajes.append(respuesta.message)
    return respuesta.message.content or "", llamadas_hechas


async def procesar_mensaje(mensaje_usuario, mensajes):
    """Atiende un mensaje desde la API web (Vue)."""
    mensajes.append({"role": "user", "content": mensaje_usuario})

    async with abrir_conexion() as sesion:
        herramientas_mcp = (await sesion.list_tools()).tools
        herramientas = convertir_herramientas(herramientas_mcp)
        texto, depuracion = await responder(sesion, herramientas, mensajes)

    return texto, mensajes, depuracion


async def conversar():
    """Chat de consola."""
    async with abrir_conexion() as sesion:
        herramientas_mcp = (await sesion.list_tools()).tools
        herramientas = convertir_herramientas(herramientas_mcp)
        mensajes = iniciar_conversacion()

        mostrar_configuracion()
        print("\nHerramientas MCP descubiertas:")
        for herramienta in herramientas_mcp:
            descripcion = (herramienta.description or "").strip()
            resumen = descripcion.splitlines()[0] if descripcion else ""
            print(f"- {herramienta.name}: {resumen}")

        print("\nAsistente académico iniciado.")
        print("Escribe 'salir' para terminar.\n")
        while True:
            mensaje_usuario = input("Tú: ")
            if mensaje_usuario.lower() == "salir":
                print("\nConversación finalizada.")
                break

            mensajes.append({"role": "user", "content": mensaje_usuario})
            texto, _ = await responder(
                sesion, herramientas, mensajes, mostrar=True
            )
            print("\nAsistente:", texto)

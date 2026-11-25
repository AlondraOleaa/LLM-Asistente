import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
from cliente.cliente_mcp import abrir_conexion
from cliente.cliente_ollama import consultar_modelo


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
    nombre = llamada.function.name
    argumentos = llamada.function.arguments
    try:
        resultado = await sesion.call_tool(
            nombre,
            argumentos
        )
        # Verificar si MCP reportó un error
        if resultado.isError:
            print(f"\nError al ejecutar la herramienta: {nombre}")
        return resultado
    except Exception as error:
        print(f"\nError de comunicación con MCP: {error}")
        raise

# procesae mensaje para regresarla a vue

async def procesar_mensaje(mensaje_usuario, mensajes):

    # Guardar la información de depuración de esta consulta
    depuracion = []

    # Agregar el mensaje del usuario al historial
    mensajes.append({
        "role": "user",
        "content": mensaje_usuario
    })

    async with abrir_conexion() as sesion:

        # Obtener las herramientas MCP
        respuesta_herramientas = await sesion.list_tools()
        herramientas_mcp = respuesta_herramientas.tools

        # Convertirlas al formato de Ollama
        herramientas = convertir_herramientas(herramientas_mcp)

        # Consultar a Qwen3
        respuesta = consultar_modelo(mensajes, herramientas)

        # Ejecutar las herramientas que solicite Qwen3
        while respuesta.message.tool_calls:

            # Guardar la respuesta de Qwen3
            mensajes.append(respuesta.message)

            for llamada in respuesta.message.tool_calls:

                # Ejecutar la herramienta
                resultado = await ejecutar_herramienta(
                    sesion,
                    llamada
                )

                # Obtener el contenido del resultado MCP
                contenido = "\n".join(
                    elemento.text
                    for elemento in resultado.content
                    if hasattr(elemento, "text")
                )

                # Registrar información de depuración
                depuracion.append({
                    "herramienta": llamada.function.name,
                    "argumentos": llamada.function.arguments,
                    "resultado": contenido,
                    "estado": "error" if resultado.isError else "correcto"
                })

                if resultado.isError:
                    contenido = (
                        "ERROR: La herramienta no pudo completar "
                        "la operación. No afirmes que fue exitosa. "
                        "Detalle del sistema: " + contenido
                    )
                else:
                    contenido = (
                        "OPERACIÓN EJECUTADA CORRECTAMENTE.\n"
                        + contenido
                    )

                mensajes.append({
                    "role": "tool",
                    "tool_name": llamada.function.name,
                    "content": contenido
                })

            # Consultar nuevamente a Qwen3
            respuesta = consultar_modelo(mensajes, herramientas)

        # Guardar la respuesta final
        mensajes.append(respuesta.message)

    return respuesta.message.content or "", mensajes, depuracion

async def conversar():

    async with abrir_conexion() as sesion:

        # Obtener las herramientas MCP
        respuesta_herramientas = await sesion.list_tools()
        herramientas_mcp = respuesta_herramientas.tools

        # Convertirlas al formato de Ollama
        herramientas = convertir_herramientas(herramientas_mcp)

        # Iniciar conversación
        mensajes = iniciar_conversacion()

        print("\nAsistente académico iniciado.")
        print("Escribe 'salir' para terminar.\n")

        while True:

            mensaje_usuario = input("Tú: ")

            if mensaje_usuario.lower() == "salir":
                print("\nConversación finalizada.")
                break

            mensajes.append({
                "role": "user",
                "content": mensaje_usuario
            })

            # Consultar a Qwen3
            respuesta = consultar_modelo(mensajes, herramientas)

            # Revisar si Qwen3 solicita herramientas
            while respuesta.message.tool_calls:

                # Guardar la respuesta de Qwen3
                mensajes.append(respuesta.message)

                for llamada in respuesta.message.tool_calls:

                    # Ejecutar la herramienta solicitada
                    resultado = await ejecutar_herramienta(
                        sesion,
                        llamada
                    )
                    print("\n--- DEPURACIÓN DE HERRAMIENTA ---")
                    print("Herramienta ejecutada:", llamada.function.name)
                    print("Argumentos:", llamada.function.arguments)
                    print("Resultado MCP:", resultado)
                    print("--------------------------------\n")

                    # Obtener el contenido del resultado MCP
                    contenido = "\n".join(
                        elemento.text
                        for elemento in resultado.content
                        if hasattr(elemento, "text")
                    )
                    
                    if resultado.isError:
                        contenido = (
                            "ERROR: La herramienta no pudo completar la operación. "
                            "El sistema rechazó la solicitud. "
                            "Informa al usuario del motivo exacto del error. "
                            "No afirmes que la operación fue exitosa."
                            "\nDetalle devuelto por el sistema: "
                            + contenido
                        )

                    else:
                        contenido = (
                            "OPERACIÓN EJECUTADA CORRECTAMENTE.\n"
                            + contenido
                        )
                    mensajes.append({
                        "role": "tool",
                        "tool_name": llamada.function.name,
                        "content": contenido
                    })
                # Consultar nuevamente a Qwen3
                respuesta = consultar_modelo(mensajes, herramientas)

            # Mostrar la respuesta final
            mensajes.append(respuesta.message)

            print("\nAsistente:", respuesta.message.content)
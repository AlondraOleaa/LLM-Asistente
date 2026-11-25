import ollama
# Modelo que utilizará nuestro asistente
MODELO = "qwen3:4b"


def consultar_modelo(mensajes, herramientas=None):

    respuesta = ollama.chat(
        model=MODELO,
        messages=mensajes,
        tools=herramientas
    )

    return respuesta

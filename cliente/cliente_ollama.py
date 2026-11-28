import ollama
from configuracion import LLM_BASE_URL, LLM_MODELO

# Modelo y URL de la API vienen de config.json o variables de entorno
MODELO = LLM_MODELO
cliente = ollama.Client(host=LLM_BASE_URL)

def consultar_modelo(mensajes, herramientas=None):
    respuesta = cliente.chat(
        model=MODELO,
        messages=mensajes,
        tools=herramientas
    )

    return respuesta

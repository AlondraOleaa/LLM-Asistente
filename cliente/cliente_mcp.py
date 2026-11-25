from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from contextlib import asynccontextmanager

# Dirección del servidor MCP
DIRECCION_SERVIDOR = "http://127.0.0.1:8000/mcp"


async def conectar_servidor():
    """
    Establece la conexión con el servidor MCP
    y obtiene las herramientas disponibles.
    """

    async with streamable_http_client(DIRECCION_SERVIDOR) as (entrada, salida, _):
        async with ClientSession(entrada, salida) as sesion:

            # Inicializar la sesión MCP
            await sesion.initialize()

            # Consultar las herramientas disponibles
            respuesta = await sesion.list_tools()

            print("\nConexión con el servidor MCP establecida.")
            print("\nHerramientas disponibles:")

            for herramienta in respuesta.tools:
                print(f"- {herramienta.name}: {herramienta.description}")

            return respuesta.tools
        
@asynccontextmanager
async def abrir_conexion():

    async with streamable_http_client(DIRECCION_SERVIDOR) as (entrada, salida, _):

        async with ClientSession(entrada, salida) as sesion:

            await sesion.initialize()

            yield sesion
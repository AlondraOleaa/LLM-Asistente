from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from contextlib import asynccontextmanager

from configuracion import MCP_URL
# Dirección del servidor MCP (viene de config.json o variables de entorno)
DIRECCION_SERVIDOR = MCP_URL

@asynccontextmanager
async def abrir_conexion():
    async with streamable_http_client(DIRECCION_SERVIDOR) as (entrada, salida, _):
        async with ClientSession(entrada, salida) as sesion:
            await sesion.initialize()
            yield sesion
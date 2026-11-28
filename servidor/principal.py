from mcp.server.fastmcp import FastMCP
from starlette.responses import PlainTextResponse
from configuracion import MCP_HOST, MCP_PORT, MCP_PATH, MCP_URL

mcp = FastMCP(
    "Asistente Academico",
    host=MCP_HOST,
    port=MCP_PORT,
    streamable_http_path=MCP_PATH,
)

@mcp.custom_route("/", methods=["GET"])
async def pagina_inicio(solicitud):
    return PlainTextResponse(
        f"Servicio MCP - Asistente Académico (activo).")


# registrar herramientas del servidor MCP
import servidor.herramientas

if __name__ == "__main__":
    from servidor.principal import mcp as servidor_con_herramientas

    print("Servidor MCP del Asistente Académico iniciado")
    print(f"URL MCP: {MCP_URL}")
    servidor_con_herramientas.run(transport="streamable-http")
    # medio de comunicacion mediante http

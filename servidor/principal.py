from mcp.server.fastmcp import FastMCP

# Crear el servidor MCP
mcp = FastMCP("Asistente Academico")

# registrar herramientas del servidor MCP
import servidor.herramientas

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
    # medio de comunicacion mediante http 


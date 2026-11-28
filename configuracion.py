import json
import os
from pathlib import Path

CARPETA = Path(__file__).resolve().parent

VALORES_POR_DEFECTO = {
    "mcp": {
        "scheme": "http",
        "host": "127.0.0.1",
        "port": 8000,
        "path": "/mcp",
    },
    "llm": {
        "provider": "ollama",
        "baseUrl": "http://localhost:11434",
        "model": "qwen3:4b",
    },
}

# variable de entorno -> (sección, clave)
VARIABLES_DE_ENTORNO = {
    "MCP_SCHEME": ("mcp", "scheme"),
    "MCP_HOST": ("mcp", "host"),
    "MCP_PORT": ("mcp", "port"),
    "MCP_PATH": ("mcp", "path"),
    "LLM_BASE_URL": ("llm", "baseUrl"),
    "LLM_MODEL": ("llm", "model"),
}


def cargar_configuracion():
    """Devuelve la configuración efectiva como diccionario."""
    config = {seccion: dict(valores)
              for seccion, valores in VALORES_POR_DEFECTO.items()}

    ruta = Path(os.environ.get("ASISTENTE_CONFIG", CARPETA / "config.json"))
    if ruta.is_file():
        with open(ruta, encoding="utf-8") as archivo:
            for seccion, valores in json.load(archivo).items():
                config.setdefault(seccion, {}).update(valores)

    for variable, (seccion, clave) in VARIABLES_DE_ENTORNO.items():
        if variable in os.environ:
            config[seccion][clave] = os.environ[variable]

    config["mcp"]["port"] = int(config["mcp"]["port"])
    if not config["mcp"]["path"].startswith("/"):
        config["mcp"]["path"] = "/" + config["mcp"]["path"]
    config["llm"]["baseUrl"] = config["llm"]["baseUrl"].rstrip("/")
    return config


CONFIG = cargar_configuracion()

MCP_HOST = CONFIG["mcp"]["host"]
MCP_PORT = CONFIG["mcp"]["port"]
MCP_PATH = CONFIG["mcp"]["path"]
MCP_URL = f'{CONFIG["mcp"]["scheme"]}://{MCP_HOST}:{MCP_PORT}{MCP_PATH}'

LLM_BASE_URL = CONFIG["llm"]["baseUrl"]
LLM_MODELO = CONFIG["llm"]["model"]
# La librería de Ollama envía las conversaciones a esta ruta.
LLM_URL_CHAT = f"{LLM_BASE_URL}/api/chat"


def mostrar_configuracion():
    """Imprime la configuración efectiva (no contiene secretos)."""
    print("\nConfiguración efectiva")
    print(f"Modelo local: {LLM_MODELO}")
    print(f"API del LLM: {LLM_URL_CHAT}")
    print(f"Servidor MCP: {MCP_URL}")

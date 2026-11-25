
import pytest

from cliente.cliente_mcp import abrir_conexion


@pytest.mark.asyncio
async def test_conectar_servidor_mcp():
    async with abrir_conexion() as sesion:
        respuesta = await sesion.list_tools()
        nombres_herramientas = [
            herramienta.name
            for herramienta in respuesta.tools
        ]
        herramientas_esperadas = [
            "consultar_salones",
            "registrar_evento",
            "reservar_salon",
            "consultar_eventos",
            "modificar_evento",
            "cancelar_evento",
            "consultar_disponibilidad"
        ]
        assert len(nombres_herramientas) == 7
        for nombre in herramientas_esperadas:
            assert nombre in nombres_herramientas

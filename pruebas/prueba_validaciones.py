import pytest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from servidor.validaciones import (
    validar_texto_obligatorio,
    validar_entero_positivo,
    validar_datos_evento,
    validar_fechas_reservacion
)

def test_validar_texto_obligatorio():
    resultado = validar_texto_obligatorio(
        "Conferencia de Python",
        "nombre"
    )
    assert resultado == "Conferencia de Python"

def test_rechazar_texto_vacio():
    with pytest.raises(ValueError):
        validar_texto_obligatorio("", "nombre")

def test_validar_entero_positivo():
    resultado = validar_entero_positivo(
        40,
        "cantidad de asistentes"
    )
    assert resultado == 40

def test_rechazar_entero_no_positivo():
    with pytest.raises(ValueError):
        validar_entero_positivo(0, "cantidad de asistentes")


def test_validar_datos_evento():
    evento = validar_datos_evento(
        "Conferencia de Inteligencia Artificial",
        "Conferencia sobre inteligencia artificial.",
        "Alondra Olea",
        45
    )
    assert evento is not None

def test_rechazar_evento_sin_nombre():
    with pytest.raises(ValueError):
        validar_datos_evento(
            "",
            "Taller de programación.",
            "Departamento de Sistemas",
            30
        )

def test_validar_fechas_reservacion():
    zona = ZoneInfo("America/Mazatlan")

    inicio = datetime.now(zona) + timedelta(days=2)
    fin = inicio + timedelta(hours=2)

    resultado = validar_fechas_reservacion(
        inicio.isoformat(),
        fin.isoformat()
    )
    assert resultado["fecha_inicio"]
    assert resultado["fecha_fin"]

def test_rechazar_fecha_pasada():
    with pytest.raises(ValueError):
        validar_fechas_reservacion(
            "2020-01-01T10:00:00-07:00",
            "2020-01-01T12:00:00-07:00"
        )
        
def test_rechazar_horario_incorrecto():
    zona = ZoneInfo("America/Mazatlan")
    inicio = datetime.now(zona) + timedelta(days=2)

    with pytest.raises(ValueError):
        validar_fechas_reservacion(
            inicio.isoformat(),
            inicio.isoformat()
        )

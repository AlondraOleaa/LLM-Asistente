import sqlite3
import pytest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from servidor.herramientas import registrar_evento, reservar_salon
from baseDatos.conexion import RUTA_SQL

@pytest.fixture
def preparar_base_datos(tmp_path, monkeypatch):
    ruta_bd = tmp_path / "prueba_academica.db"
    # Redirigir la conexión hacia la base de datos temporal
    monkeypatch.setattr(
        "baseDatos.conexion.RUTA_BD",
        ruta_bd
    )
    # Crear las tablas
    instrucciones = RUTA_SQL.read_text(encoding="utf-8")
    conexion = sqlite3.connect(ruta_bd)
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.executescript(instrucciones)

    # Registrar un salón de prueba
    conexion.execute(
        """
        INSERT INTO salones
        (nombre, capacidad, ubicacion, equipamiento)
        VALUES (?, ?, ?, ?)
        """,
        (
            "Aula de prueba",
            40,
            "Edificio de prueba",
            '["Proyector", "Internet"]'
        )
    )
    conexion.commit()
    conexion.close()

def test_registrar_evento(preparar_base_datos):
    resultado = registrar_evento(
        "Seminario de Desarrollo de Software",
        "Seminario sobre nuevas tecnologías de desarrollo.",
        "Alondra Olea",
        35
    )
    assert resultado["id_evento"] > 0
    assert resultado["estado"] == "pendiente"


def test_reservar_salon(preparar_base_datos):
    # Primero registrar un evento
    evento = registrar_evento(
        "Congreso de prueba",
        "Evento utilizado para probar reservaciones.",
        "Alondra Olea",
        35
    )
    # Generar una fecha futura
    zona = ZoneInfo("America/Mazatlan")
    inicio = datetime.now(zona) + timedelta(days=5)
    fin = inicio + timedelta(hours=2)
    # Reservar el salón
    resultado = reservar_salon(
        evento["id_evento"],
        1,
        inicio.isoformat(),
        fin.isoformat()
    )
    assert resultado["id_reservacion"] > 0
    assert resultado["id_evento"] == evento["id_evento"]
    assert resultado["salon"] == "Aula de prueba"
    assert resultado["estado"] == "activa"

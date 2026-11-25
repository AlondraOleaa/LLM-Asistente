
import sqlite3
import pytest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from baseDatos.conexion import RUTA_SQL, obtener_conexion
from servidor.herramientas import registrar_evento, reservar_salon


@pytest.fixture
def preparar_base_datos(tmp_path, monkeypatch):

    ruta_bd = tmp_path / "prueba_reservacion.db"

    monkeypatch.setattr(
        "baseDatos.conexion.RUTA_BD",
        ruta_bd
    )

    instrucciones = RUTA_SQL.read_text(encoding="utf-8")

    conexion = sqlite3.connect(ruta_bd)
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.executescript(instrucciones)

    conexion.execute(
        """
        INSERT INTO salones
        (nombre, capacidad, ubicacion, equipamiento)
        VALUES (?, ?, ?, ?)
        """,
        (
            "Aula de reservaciones",
            40,
            "Edificio de prueba",
            '["Proyector", "Internet"]'
        )
    )

    conexion.commit()
    conexion.close()


def test_crear_reservacion_y_confirmar_evento(preparar_base_datos):

    # Registrar un evento
    evento = registrar_evento(
        "Taller de Python para principiantes",
        "Taller de programación utilizado para pruebas.",
        "Alondra Olea",
        30
    )

    id_evento = evento["id_evento"]

    assert evento["estado"] == "pendiente"

    # Definir una fecha futura
    zona = ZoneInfo("America/Mazatlan")

    inicio = datetime.now(zona) + timedelta(days=5)
    fin = inicio + timedelta(hours=2)

    # Reservar el salón
    resultado = reservar_salon(
        id_evento,
        1,
        inicio.isoformat(),
        fin.isoformat()
    )

    assert resultado["estado"] == "activa"
    assert resultado["id_evento"] == id_evento
    assert resultado["salon"] == "Aula de reservaciones"

    # Comprobar los cambios directamente en la base de datos
    with obtener_conexion() as conexion:

        evento_actualizado = conexion.execute(
            """
            SELECT estado
            FROM eventos
            WHERE id_evento = ?
            """,
            (id_evento,)
        ).fetchone()

        reservacion = conexion.execute(
            """
            SELECT estado, id_salon
            FROM reservaciones
            WHERE id_evento = ?
            """,
            (id_evento,)
        ).fetchone()

    assert evento_actualizado[0] == "confirmado"
    assert reservacion[0] == "activa"
    assert reservacion[1] == 1

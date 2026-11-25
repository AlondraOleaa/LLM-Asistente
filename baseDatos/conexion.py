import sqlite3
from pathlib import Path
# Rutas de los archivos
CARPETA = Path(__file__).resolve().parent.parent
RUTA_BD = CARPETA / "datos" / "asistente_academico.db"
RUTA_SQL = CARPETA / "baseDatos" / "estructura.sql"

def obtener_conexion():
    RUTA_BD.parent.mkdir(parents=True, exist_ok=True)

    conexion = sqlite3.connect(RUTA_BD)
    conexion.execute("PRAGMA foreign_keys = ON")

    return conexion


def inicializar_base_datos():
    with obtener_conexion() as conexion:
        instrucciones = RUTA_SQL.read_text(encoding="utf-8")
        conexion.executescript(instrucciones)

    print("¡Base de datos creada con éxito!")


if __name__ == "__main__":
    inicializar_base_datos()

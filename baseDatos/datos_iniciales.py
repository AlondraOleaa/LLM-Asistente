import json
from datetime import datetime
from baseDatos.conexion import inicializar_base_datos, obtener_conexion, RUTA_SQL
#Salones iniciales, columnas: nombre, capacidad, ubicacion, equipamiento

SALONES_INICIALES = [
    (
        "Aula EB01",
        40,
        "Edificio B",
        ["Proyector", "Pizarrón", "Aire acondicionado", "Internet", "Computadora solo para profesor"]
    ),
    (
        "Aula EB02",
        40,
        "Edificio B",
        ["Proyector", "Pizarrón", "Aire acondicionado", "Internet", "Computadora solo para profesor"]
    ),
    (
        "Aula EC01",
        30,
        "Edificio C",
        ["Proyector", "Pizarrón", "Aire acondicionado", "Internet", "Computadora solo para profesor"]
    ),
    (
        "Aula CC01",
        25,
        "Edificio Centro de Computo",
        ["Proyector", "Pizarrón", "Aire acondicionado", "Internet", "Computadoras solo para profesor"]
    ),
    (
        "Aula CCDM",
        28,
        "Edificio Centro de Computo",
        ["Proyector", "Micrófono", "Bocinas", "Aire acondicionado", "Computadoras para estudiantes", "Internet", "Computadoras sistema operativo IOS"]
    )
]


def insertar_salones():
    # Asegurar que la base de datos y las tablas existan
    inicializar_base_datos()
    with obtener_conexion() as conexion:
        cursor = conexion.cursor()
        cursor.executemany(
            """
            INSERT OR IGNORE INTO salones
            (nombre, capacidad, ubicacion, equipamiento, activo)
            VALUES (?, ?, ?, ?, 1)
            """,
            [
                (
                    nombre,
                    capacidad,
                    ubicacion,
                    json.dumps(equipamiento, ensure_ascii=False)
                    
                )
                for nombre, capacidad, ubicacion, equipamiento
                in SALONES_INICIALES
            ]
        )

        print(f"Se agregaron {cursor.rowcount} salones nuevos.")


def consultar_salones():
    with obtener_conexion() as conexion:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id_salon, nombre, capacidad, ubicacion, equipamiento
            FROM salones
        """)

        salones = cursor.fetchall()

        print("\n--- SALONES REGISTRADOS ---")

        for salon in salones:
            print(f"\nID: {salon[0]}")
            print(f"Nombre: {salon[1]}")
            print(f"Capacidad: {salon[2]} personas")
            print(f"Ubicación: {salon[3]}")
            print(f"Equipamiento: {salon[4]}")


from datetime import datetime

# eventos columnas: nombre, descripcion, responsable, cantidad_asistentes, estado, fecha_creacion
def insertar_eventos():
    with obtener_conexion() as conexion:
        cursor = conexion.cursor()

        fecha_actual = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        eventos = [
            (
                "Conferencia de Inteligencia Artificial",
                "Conferencia sobre aplicaciones de inteligencia artificial.",
                "Alondra Olea",
                45,
                "pendiente",
                fecha_actual
            ),
            (
                "Taller de Python para principiantes",
                "Taller introductorio de programación con Python.",
                "Departamento de Sistemas",
                25,
                "pendiente",
                fecha_actual
            )
        ]

        for evento in eventos:
            cursor.execute("""
                INSERT INTO eventos (
                    nombre,
                    descripcion,
                    responsable,
                    cantidad_asistentes,
                    estado,
                    fecha_creacion
                )
                SELECT ?, ?, ?, ?, ?, ?
                WHERE NOT EXISTS (
                    SELECT 1 FROM eventos
                    WHERE nombre = ? AND responsable = ?
                )
            """, evento + (evento[0], evento[2]))

        print(f"Se agregaron {cursor.rowcount} eventos nuevos.")

def consultar_eventos():
    with obtener_conexion() as conexion:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id_evento, nombre, responsable,
                   cantidad_asistentes, estado
            FROM eventos
        """)

        eventos = cursor.fetchall()

        print("\n--- EVENTOS REGISTRADOS ---")

        for evento in eventos:
            print(f"\nID: {evento[0]}")
            print(f"Nombre: {evento[1]}")
            print(f"Responsable: {evento[2]}")
            print(f"Asistentes: {evento[3]}")
            print(f"Estado: {evento[4]}")

if __name__ == "__main__":
    insertar_salones()
    insertar_eventos()
    consultar_salones()
    consultar_eventos()
    print("\n¡Datos iniciales registrados con éxito!")

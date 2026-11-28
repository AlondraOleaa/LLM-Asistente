from servidor.principal import mcp
from baseDatos.conexion import obtener_conexion
from datetime import datetime
from typing import Annotated
from pydantic import Field
from zoneinfo import ZoneInfo
from servidor.validaciones import validar_datos_evento, validar_entero_positivo
from servidor.validaciones import validar_fechas_reservacion


# Tipos con descripción: aparecen en el esquema de parámetros que ve el LLM
IdEvento = Annotated[int, Field(
    description="Identificador numérico del evento (id_evento).")]
IdSalon = Annotated[int, Field(
    description="Identificador numérico del salón (id_salon).")]
Nombre = Annotated[str, Field(
    description="Nombre del evento, por ejemplo 'Congreso de Ingeniería'.")]
Descripcion = Annotated[str, Field(
    description="Descripción breve del evento. Puede ir vacía.")]
Responsable = Annotated[str, Field(
    description="Nombre de la persona responsable del evento.")]
Asistentes = Annotated[int, Field(
    description="Cantidad de asistentes esperados (entero mayor que cero).")]
FechaInicio = Annotated[str, Field(
    description="Fecha y hora de inicio en formato ISO 8601 con zona "
                "horaria, por ejemplo 2026-12-01T10:00:00-07:00.")]
FechaFin = Annotated[str, Field(
    description="Fecha y hora de fin en formato ISO 8601 con zona "
                "horaria; debe ser posterior al inicio.")]


@mcp.tool()
# el mcp.tool() registra que la función es una herramienta MCP
def consultar_salones() -> list[dict] | str:
    """Consulta los salones registrados en el sistema
    y devuelve su información."""

    with obtener_conexion() as conexion:
        salones = conexion.execute(
            """
            SELECT id_salon, nombre, capacidad,
                   ubicacion, equipamiento, activo
            FROM salones
            ORDER BY id_salon
            """
        ).fetchall()

    if not salones:
        return "No hay salones registrados en el sistema."

    resultado = []

    for salon in salones:
        resultado.append({
            "id_salon": salon[0],
            "nombre": salon[1],
            "capacidad": salon[2],
            "ubicacion": salon[3],
            "equipamiento": salon[4],
            "activo": bool(salon[5])
        })

    return resultado



@mcp.tool()
def registrar_evento(
    nombre: Nombre,
    descripcion: Descripcion,
    responsable: Responsable,
    cantidad_asistentes: Asistentes
) -> dict:
    """
    Registra un nuevo evento académico en el sistema.
    """

    # Validar los datos recibidos
    datos = validar_datos_evento(
        nombre,
        descripcion,
        responsable,
        cantidad_asistentes
    )

    # Obtener la fecha y hora actual
    fecha_creacion = datetime.now(
        ZoneInfo("America/Mazatlan")
    ).isoformat()

    # Guardar el evento en la base de datos
    with obtener_conexion() as conexion:
        cursor = conexion.execute(
            """
            INSERT INTO eventos (
                nombre,
                descripcion,
                responsable,
                cantidad_asistentes,
                fecha_creacion
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                datos["nombre"],
                datos["descripcion"],
                datos["responsable"],
                datos["cantidad_asistentes"],
                fecha_creacion
            )
        )

        id_evento = cursor.lastrowid

    return {
        "mensaje": "Evento registrado correctamente.",
        "id_evento": id_evento,
        "nombre": datos["nombre"],
        "estado": "pendiente"
    }




@mcp.tool()
def reservar_salon(
    id_evento: IdEvento,
    id_salon: IdSalon,
    fecha_inicio: FechaInicio,
    fecha_fin: FechaFin
) -> dict:
    """
    Reserva un salón para un evento académico.
    """

    # Validar y normalizar las fechas
    fechas = validar_fechas_reservacion(fecha_inicio, fecha_fin)

    with obtener_conexion() as conexion:

        # Iniciar una transacción que bloquea otras escrituras
        conexion.execute("BEGIN IMMEDIATE")

        # 1. Verificar que el evento exista
        evento = conexion.execute(
            """
            SELECT cantidad_asistentes, estado
            FROM eventos
            WHERE id_evento = ?
            """,
            (id_evento,)
        ).fetchone()

        if evento is None:
            raise ValueError("El evento seleccionado no existe.")

        cantidad_asistentes, estado = evento

        if estado == "cancelado":
            raise ValueError("No se puede reservar un evento cancelado.")

        if estado == "confirmado":
            raise ValueError(
                "El evento ya tiene una reservación confirmada."
            )

        # 2. Verificar que el salón exista y esté activo
        salon = conexion.execute(
            """
            SELECT nombre, capacidad, activo
            FROM salones
            WHERE id_salon = ?
            """,
            (id_salon,)
        ).fetchone()

        if salon is None:
            raise ValueError("El salón seleccionado no existe.")

        nombre_salon, capacidad, activo = salon

        if not activo:
            raise ValueError("El salón seleccionado está inactivo.")

        if capacidad < cantidad_asistentes:
            raise ValueError(
                "El salón no tiene capacidad suficiente para los asistentes del evento."
            )

        # 3. Comprobar disponibilidad dentro de la misma transacción
        reservaciones = conexion.execute(
            """
            SELECT COUNT(*)
            FROM reservaciones
            WHERE id_salon = ?
              AND estado = 'activa'
              AND fecha_inicio < ?
              AND fecha_fin > ?
            """,
            (
                id_salon,
                fechas["fecha_fin"],
                fechas["fecha_inicio"]
            )
        ).fetchone()[0]

        if reservaciones > 0:
            raise ValueError(
                "El salón ya tiene una reservación en ese horario."
            )

        # 4. Registrar la reservación
        fecha_creacion = datetime.now(
            ZoneInfo("America/Mazatlan")
        ).isoformat()

        cursor = conexion.execute(
            """
            INSERT INTO reservaciones (
                id_evento, id_salon, fecha_inicio,
                fecha_fin, fecha_creacion
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                id_evento,
                id_salon,
                fechas["fecha_inicio"],
                fechas["fecha_fin"],
                fecha_creacion
            )
        )

        id_reservacion = cursor.lastrowid

        # 5. Cambiar el estado del evento a confirmado
        conexion.execute(
            """
            UPDATE eventos
            SET estado = 'confirmado'
            WHERE id_evento = ?
            """,
            (id_evento,)
        )

    # La transacción se confirma al salir correctamente del bloque
    return {
        "mensaje": "Reservación realizada correctamente.",
        "id_reservacion": id_reservacion,
        "id_evento": id_evento,
        "salon": nombre_salon,
        "fecha_inicio": fechas["fecha_inicio"],
        "fecha_fin": fechas["fecha_fin"],
        "estado": "activa"
    }


# Aqui necesitamos relacionar las tres tablas
@mcp.tool()
def consultar_eventos() -> list[dict] | str:
    """
    Consulta los eventos registrados y sus reservaciones.
    """

    with obtener_conexion() as conexion:
        eventos = conexion.execute(
            """
            SELECT
                e.id_evento,
                e.nombre,
                e.descripcion,
                e.responsable,
                e.cantidad_asistentes,
                e.estado,
                e.fecha_creacion,
                r.id_reservacion,
                s.nombre,
                r.fecha_inicio,
                r.fecha_fin,
                r.estado
            FROM eventos e
            LEFT JOIN reservaciones r
                ON e.id_evento = r.id_evento
                AND r.estado = 'activa'
            LEFT JOIN salones s
                ON r.id_salon = s.id_salon
            ORDER BY e.id_evento
            """
        ).fetchall()

    if not eventos:
        return "No hay eventos registrados en el sistema."

    resultado = []

    for evento in eventos:
        resultado.append({
            "id_evento": evento[0],
            "nombre": evento[1],
            "descripcion": evento[2],
            "responsable": evento[3],
            "cantidad_asistentes": evento[4],
            "estado": evento[5],
            "fecha_creacion": evento[6],
            "reservacion": {
                "id_reservacion": evento[7],
                "salon": evento[8],
                "fecha_inicio": evento[9],
                "fecha_fin": evento[10],
                "estado": evento[11]
            } if evento[7] is not None else None
        })

    return resultado


@mcp.tool()
def consultar_reservaciones() -> list[dict] | str:
    """
    Consulta las reservaciones activas cuya fecha de inicio
    todavía no ha pasado.
    """

    # Obtener la fecha y hora actual de Mazatlán
    ahora = datetime.now(ZoneInfo("America/Mazatlan"))

    with obtener_conexion() as conexion:
        reservaciones = conexion.execute(
            """
            SELECT
                r.id_reservacion,
                e.id_evento,
                e.nombre,
                s.nombre,
                r.fecha_inicio,
                r.fecha_fin,
                r.estado
            FROM reservaciones r
            INNER JOIN eventos e
                ON r.id_evento = e.id_evento
            INNER JOIN salones s
                ON r.id_salon = s.id_salon
            WHERE r.estado = 'activa'
                AND r.fecha_inicio > ?
            ORDER BY r.fecha_inicio
            """,
            (ahora.isoformat(),)
        ).fetchall()

    if not reservaciones:
        return "No tienes reservaciones futuras activas."

    resultado = []

    for reservacion in reservaciones:
        resultado.append({
            "id_reservacion": reservacion[0],
            "id_evento": reservacion[1],
            "evento": reservacion[2],
            "salon": reservacion[3],
            "fecha_inicio": reservacion[4],
            "fecha_fin": reservacion[5],
            "estado": reservacion[6]
        })

    return resultado

@mcp.tool()
def modificar_evento(
    id_evento: IdEvento,
    nombre: Nombre,
    descripcion: Descripcion,
    responsable: Responsable,
    cantidad_asistentes: Asistentes
) -> dict:
    """
    Modifica la información de un evento académico.
    """

    # Validar los nuevos datos
    datos = validar_datos_evento(
        nombre,
        descripcion,
        responsable,
        cantidad_asistentes
    )

    with obtener_conexion() as conexion:
        # Buscar el evento
        evento = conexion.execute(
            """
            SELECT estado
            FROM eventos
            WHERE id_evento = ?
            """,
            (id_evento,)
        ).fetchone()

        if evento is None:
            raise ValueError("El evento seleccionado no existe.")

        if evento[0] == "cancelado":
            raise ValueError(
                "No se puede modificar un evento cancelado."
            )

        # Comprobar si tiene una reservación activa
        reservacion = conexion.execute(
            """
            SELECT s.capacidad
            FROM reservaciones r
            INNER JOIN salones s
                ON r.id_salon = s.id_salon
            WHERE r.id_evento = ?
              AND r.estado = 'activa'
            """,
            (id_evento,)
        ).fetchone()

        if reservacion is not None:
            capacidad_salon = reservacion[0]

            if datos["cantidad_asistentes"] > capacidad_salon:
                raise ValueError(
                    "La cantidad de asistentes supera "
                    "la capacidad del salón reservado."
                )

        # Actualizar los datos del evento
        conexion.execute(
            """
            UPDATE eventos
            SET nombre = ?,
                descripcion = ?,
                responsable = ?,
                cantidad_asistentes = ?
            WHERE id_evento = ?
            """,
            (
                datos["nombre"],
                datos["descripcion"],
                datos["responsable"],
                datos["cantidad_asistentes"],
                id_evento
            )
        )

    return {
        "mensaje": "Evento modificado correctamente.",
        "id_evento": id_evento,
        "nombre": datos["nombre"],
        "responsable": datos["responsable"],
        "cantidad_asistentes": datos["cantidad_asistentes"]
    }


@mcp.tool()
def cancelar_evento(id_evento: IdEvento) -> dict:
    """
    Cancela un evento académico y su reservación activa, si existe.
    """

    with obtener_conexion() as conexion:
        # Buscar el evento
        evento = conexion.execute(
            """
            SELECT nombre, estado
            FROM eventos
            WHERE id_evento = ?
            """,
            (id_evento,)
        ).fetchone()

        if evento is None:
            raise ValueError("El evento seleccionado no existe.")

        nombre, estado = evento

        if estado == "cancelado":
            raise ValueError("El evento ya se encuentra cancelado.")

        # Cancelar el evento
        conexion.execute(
            """
            UPDATE eventos
            SET estado = 'cancelado'
            WHERE id_evento = ?
            """,
            (id_evento,)
        )

        # Cancelar su reservación activa, si existe
        cursor = conexion.execute(
            """
            UPDATE reservaciones
            SET estado = 'cancelada'
            WHERE id_evento = ?
              AND estado = 'activa'
            """,
            (id_evento,)
        )

        reservaciones_canceladas = cursor.rowcount

    return {
        "mensaje": "Evento cancelado correctamente.",
        "id_evento": id_evento,
        "nombre": nombre,
        "estado": "cancelado",
        "reservacion_cancelada": reservaciones_canceladas > 0
    }


@mcp.tool()
def consultar_disponibilidad(
    fecha_inicio: FechaInicio,
    fecha_fin: FechaFin,
    cantidad_asistentes: Asistentes
) -> dict:
    """
    Consulta los salones disponibles para una fecha,
    horario y cantidad de asistentes determinados.
    """

    # Validar las fechas
    fechas = validar_fechas_reservacion(
        fecha_inicio,
        fecha_fin
    )

    # Validar la cantidad de asistentes
    cantidad_asistentes = validar_entero_positivo(
        cantidad_asistentes,
        "cantidad de asistentes"
    )

    with obtener_conexion() as conexion:
        # Consultar salones activos con capacidad suficiente
        salones = conexion.execute(
            """
            SELECT
                s.id_salon,
                s.nombre,
                s.capacidad,
                s.ubicacion,
                s.equipamiento
            FROM salones s
            WHERE s.activo = 1
              AND s.capacidad >= ?
              AND NOT EXISTS (
                  SELECT 1
                  FROM reservaciones r
                  WHERE r.id_salon = s.id_salon
                    AND r.estado = 'activa'
                    AND r.fecha_inicio < ?
                    AND r.fecha_fin > ?
              )
            ORDER BY s.capacidad ASC
            """,
            (
                cantidad_asistentes,
                fechas["fecha_fin"],
                fechas["fecha_inicio"]
            )
        ).fetchall()

    if not salones:
        return {
            "mensaje": (
                "No hay salones disponibles para "
                "la fecha, horario y capacidad solicitados."
            ),
            "salones_disponibles": []
        }

    resultado = []

    for salon in salones:
        resultado.append({
            "id_salon": salon[0],
            "nombre": salon[1],
            "capacidad": salon[2],
            "ubicacion": salon[3],
            "equipamiento": salon[4]
        })

    return {
        "mensaje": "Se encontraron salones disponibles.",
        "fecha_inicio": fechas["fecha_inicio"],
        "fecha_fin": fechas["fecha_fin"],
        "cantidad_asistentes": cantidad_asistentes,
        "salones_disponibles": resultado
    }

from datetime import datetime
from zoneinfo import ZoneInfo


def validar_texto_obligatorio(valor, nombre_campo):
    """Comprueba que un texto tenga contenido."""
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(
            f"El campo '{nombre_campo}' es obligatorio."
        )

    return valor.strip()


def validar_entero_positivo(valor, nombre_campo):
    """Comprueba que un valor sea un número entero positivo."""

    try:
        numero = int(valor)
    except (ValueError, TypeError):
        raise ValueError(
            f"El campo '{nombre_campo}' debe ser un número entero."
        )

    if isinstance(valor, bool) or str(valor).strip() != str(numero):
        raise ValueError(
            f"El campo '{nombre_campo}' debe ser un número entero válido."
        )

    if numero <= 0:
        raise ValueError(
            f"El campo '{nombre_campo}' debe ser mayor que cero."
        )

    return numero


def validar_datos_evento(nombre, descripcion, responsable, cantidad_asistentes):
    """Valida la información necesaria para registrar un evento."""

    nombre = validar_texto_obligatorio(nombre, "nombre del evento")

    responsable = validar_texto_obligatorio(
        responsable, "responsable"
    )

    if not isinstance(descripcion, str):
        raise ValueError("La descripción debe ser texto.")

    cantidad_asistentes = validar_entero_positivo(
        cantidad_asistentes, "cantidad de asistentes"
    )

    return {
        "nombre": nombre,
        "descripcion": descripcion.strip(),
        "responsable": responsable,
        "cantidad_asistentes": cantidad_asistentes
    }

def validar_fechas_reservacion(fecha_inicio, fecha_fin):
    """Valida las fechas y horarios de una reservación."""

    zona_horaria = ZoneInfo("America/Mazatlan")

    try:
        inicio = datetime.fromisoformat(fecha_inicio)
        fin = datetime.fromisoformat(fecha_fin)
    except (ValueError, TypeError):
        raise ValueError(
            "Las fechas deben tener un formato válido."
        )

    if inicio.tzinfo is None or fin.tzinfo is None:
        raise ValueError(
            "Las fechas deben incluir su zona horaria."
        )

    inicio = inicio.astimezone(zona_horaria)
    fin = fin.astimezone(zona_horaria)

    ahora = datetime.now(zona_horaria)

    if inicio < ahora:
        raise ValueError(
            "La fecha de inicio no puede ser anterior a la fecha actual."
        )

    if fin <= inicio:
        raise ValueError(
            "La fecha de finalización debe ser posterior a la de inicio."
        )

    return {
        "fecha_inicio": inicio.isoformat(),
        "fecha_fin": fin.isoformat()
    }

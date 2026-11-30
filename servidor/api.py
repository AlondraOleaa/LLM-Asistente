#puente entre vue y nuestro asistente
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from uuid import uuid4
import sqlite3

import json
from baseDatos.conexion import obtener_conexion

from cliente.conversacion import (
    iniciar_conversacion,
    procesar_mensaje
)
from cliente.cliente_mcp import abrir_conexion
from configuracion import LLM_MODELO, LLM_URL_CHAT, MCP_URL

# Crear la aplicación FastAPI
app = FastAPI(
    title="API del Asistente Académico",
    description="API para gestionar eventos y reservaciones académicas.",
    version="1.0.0"
)
# Permitir la comunicación con Vue
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Almacenar los historiales de conversación
conversaciones = {}
# Estructura de los mensajes recibidos
class MensajeChat(BaseModel):
    mensaje: str
    conversacion_id: str | None = None


# Ruta principal
@app.get("/")
def inicio():
    return {
        "mensaje": "API del Asistente Académico funcionando."
    }


# Configuración efectiva y herramientas descubiertas en el servidor MCP
@app.get("/api/configuracion")
async def consultar_configuracion():
    datos = {
        "modelo": LLM_MODELO,
        "url_llm": LLM_URL_CHAT,
        "url_mcp": MCP_URL,
        "herramientas": []
    }

    try:
        async with abrir_conexion() as sesion:
            respuesta = await sesion.list_tools()

        datos["herramientas"] = [
            {
                "nombre": herramienta.name,
                "descripcion": " ".join(
                    (herramienta.description or "").split()
                )
            }
            for herramienta in respuesta.tools
        ]
    except Exception:
        datos["error"] = "No se pudo conectar con el servidor MCP."

    return datos


# Consultar los salones registrados
@app.get("/api/salones")
def consultar_salones_api():
    try:
        with obtener_conexion() as conexion:
            conexion.row_factory = sqlite3.Row
            resultados = conexion.execute("""        
                SELECT id_salon, nombre, capacidad, ubicacion,
                       equipamiento, activo
                FROM salones
                ORDER BY nombre
            """).fetchall()

        salones = []
        for salon in resultados:
            salones.append({
                "id_salon": salon["id_salon"],
                "nombre": salon["nombre"],
                "capacidad": salon["capacidad"],
                "ubicacion": salon["ubicacion"],
                "equipamiento": json.loads(salon["equipamiento"])
                    if salon["equipamiento"] else [],
                "activo": bool(salon["activo"])
            })
        return salones
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al consultar los salones: {str(error)}"
        )

# Recibir mensajes del frontend
@app.post("/api/chat")
async def enviar_mensaje(datos: MensajeChat):
    try:
        # Identificar o crear una conversación
        conversacion_id = datos.conversacion_id
        if not conversacion_id or conversacion_id not in conversaciones:
            conversacion_id = str(uuid4())
            conversaciones[conversacion_id] = iniciar_conversacion()   
        # Procesar el mensaje con Ollama y MCP
        respuesta, mensajes, depuracion = await procesar_mensaje(
            datos.mensaje,
            conversaciones[conversacion_id]
        )
        # Actualizar el historial
        conversaciones[conversacion_id] = mensajes
        return {
            "respuesta": respuesta,
            "conversacion_id": conversacion_id,
            "depuracion": depuracion
        }
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al procesar el mensaje: {str(error)}"
        )

# Consultar los eventos registrados
@app.get("/api/eventos")
def consultar_eventos_api():
    try:
        with obtener_conexion() as conexion:
            conexion.row_factory = sqlite3.Row
            resultados = conexion.execute("""
                SELECT
                    e.id_evento,
                    e.nombre,
                    e.descripcion,
                    e.responsable,
                    e.cantidad_asistentes,
                    e.estado,
                    r.fecha_inicio,
                    r.fecha_fin,
                    r.estado AS estado_reservacion,
                    s.nombre AS salon
                FROM eventos e
                LEFT JOIN reservaciones r
                    ON e.id_evento = r.id_evento
                LEFT JOIN salones s
                    ON r.id_salon = s.id_salon
                ORDER BY e.id_evento DESC
            """).fetchall()
        eventos = []
        for evento in resultados:
            eventos.append({
                "id_evento": evento["id_evento"],
                "nombre": evento["nombre"],
                "descripcion": evento["descripcion"],
                "responsable": evento["responsable"],
                "cantidad_asistentes": evento["cantidad_asistentes"],
                "estado": evento["estado"],
                "salon": evento["salon"],
                "fecha_inicio": evento["fecha_inicio"],
                "fecha_fin": evento["fecha_fin"],
                "estado_reservacion": evento["estado_reservacion"]
            })
        return eventos
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al consultar los eventos: {str(error)}"
        )
        
# Consultar las reservaciones registradas
@app.get("/api/reservaciones")
def consultar_reservaciones_api():
    try:
        with obtener_conexion() as conexion:
            conexion.row_factory = sqlite3.Row

            resultados = conexion.execute("""
                SELECT
                    r.id_reservacion,
                    r.id_evento,
                    e.nombre AS evento,
                    r.id_salon,
                    s.nombre AS salon,
                    r.fecha_inicio,
                    r.fecha_fin,
                    r.estado
                FROM reservaciones r
                INNER JOIN eventos e
                    ON r.id_evento = e.id_evento
                INNER JOIN salones s
                    ON r.id_salon = s.id_salon
                ORDER BY r.fecha_inicio DESC
            """).fetchall()
        reservaciones = []
        for reservacion in resultados:
            reservaciones.append({
                "id_reservacion": reservacion["id_reservacion"],
                "id_evento": reservacion["id_evento"],
                "evento": reservacion["evento"],
                "id_salon": reservacion["id_salon"],
                "salon": reservacion["salon"],
                "fecha_inicio": reservacion["fecha_inicio"],
                "fecha_fin": reservacion["fecha_fin"],
                "estado": reservacion["estado"]
            })
        return reservaciones
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al consultar las reservaciones: {str(error)}"
        )

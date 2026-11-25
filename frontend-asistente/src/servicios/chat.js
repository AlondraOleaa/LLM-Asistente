
const API_URL = 'http://localhost:8001'

export async function enviarMensaje(mensaje, conversacionId = null) {
  try {
    const respuesta = await fetch(`${API_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        mensaje: mensaje,
        conversacion_id: conversacionId
      })
    })

    if (!respuesta.ok) {
      const error = await respuesta.json()
      throw new Error(error.detail || 'No se pudo procesar el mensaje.')
    }

    return await respuesta.json()
  } catch (error) {
    console.error('Error al comunicarse con el asistente:', error)
    throw error
  }
}

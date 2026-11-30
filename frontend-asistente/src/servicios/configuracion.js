// Solo le pide la configuración a la API para mostrarla en el frontend
const API_URL = 'http://localhost:8001'

export async function obtenerConfiguracion() {
  try {
    const respuesta = await fetch(`${API_URL}/api/configuracion`)

    if (!respuesta.ok) {
      throw new Error('No se pudo consultar la configuración.')
    }

    return await respuesta.json()
  } catch (error) {
    console.error('Error al obtener la configuración:', error)
    throw error
  }
}

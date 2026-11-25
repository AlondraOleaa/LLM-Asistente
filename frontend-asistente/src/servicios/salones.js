const API_URL = 'http://localhost:8001'

export async function obtenerSalones() {
  try {
    const respuesta = await fetch(`${API_URL}/api/salones`)

    if (!respuesta.ok) {
      throw new Error('No se pudieron consultar los salones.')
    }

    return await respuesta.json()
  } catch (error) {
    console.error('Error al obtener los salones:', error)
    throw error
  }
}

const API_URL = 'http://localhost:8001'

export async function obtenerEventos() {
    try {
        const respuesta = await fetch(`${API_URL}/api/eventos`)

        if (!respuesta.ok) {
            throw new Error('No se pudieron consultar los eventos.')
        }

        return await respuesta.json()
    } catch (error) {
        console.error('Error al obtener los eventos:', error)
        throw error
    }
}

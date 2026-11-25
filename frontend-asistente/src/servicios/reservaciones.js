
const API_URL = 'http://localhost:8001'

export async function obtenerReservaciones() {
    try {
        const respuesta = await fetch(`${API_URL}/api/reservaciones`)

        if (!respuesta.ok) {
            throw new Error('No se pudieron consultar las reservaciones.')
        }

        return await respuesta.json()
    } catch (error) {
        console.error('Error al obtener las reservaciones:', error)
        throw error
    }
}

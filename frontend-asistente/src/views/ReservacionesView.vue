<template>
    <section class="pagina-reservaciones">
        <div class="encabezado-pagina">
            <div>
                <h1>Reservaciones</h1>
                <p>Consulta las asignaciones de salones para eventos académicos.</p>
            </div>
        </div>

        <div class="barra-filtros">
            <input v-model="busqueda" type="text" placeholder="Buscar evento o salón..." />

            <select v-model="filtroEstado">
                <option value="todos">Todos los estados</option>
                <option value="activa">Activas</option>
                <option value="cancelada">Canceladas</option>
            </select>
        </div>

        <div class="tabla-contenedor">
            <table>
                <thead>
                    <tr>
                        <th>Evento</th>
                        <th>Salón asignado</th>
                        <th>Fecha</th>
                        <th>Horario</th>
                        <th>Estado</th>
                    </tr>
                </thead>

                <tbody>
                    <tr v-if="reservacionesFiltradas.length === 0">
                        <td colspan="5" class="sin-resultados">
                            No se encontraron reservaciones.
                        </td>
                    </tr>

                    <tr v-for="reservacion in reservacionesFiltradas" :key="reservacion.id_reservacion">
                        <td><strong>{{ reservacion.evento }}</strong></td>
                        <td>{{ reservacion.salon }}</td>
                        <td>{{ formatearFecha(reservacion.fecha_inicio) }}</td>
                        <td>
                            {{ formatearHora(reservacion.fecha_inicio) }} -
                            {{ formatearHora(reservacion.fecha_fin) }}
                        </td>
                        <td>
                            <span class="estado" :class="reservacion.estado">
                                {{ textoEstado(reservacion.estado) }}
                            </span>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </section>
</template>

<script setup>

import { ref, computed, onMounted } from 'vue'
import { obtenerReservaciones } from '../servicios/reservaciones'

const busqueda = ref('')
const filtroEstado = ref('todos')
const reservaciones = ref([])

// Consultar reservaciones desde la base de datos
async function cargarReservaciones() {
    try {
        reservaciones.value = await obtenerReservaciones()
    } catch (error) {
        console.error('No fue posible cargar las reservaciones:', error)
    }
}

// Formatear la fecha
function formatearFecha(fecha) {
    if (!fecha) return 'Sin fecha'

    return new Date(fecha).toLocaleDateString('es-MX', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        timeZone: 'America/Mazatlan'
    })
}

// Formatear la hora
function formatearHora(fecha) {
    if (!fecha) return '--:--'

    return new Date(fecha).toLocaleTimeString('es-MX', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
        timeZone: 'America/Mazatlan'
    })
}

// Filtrar por evento, salón y estado
const reservacionesFiltradas = computed(() => {
    return reservaciones.value.filter(reservacion => {
        const texto = busqueda.value.toLowerCase()

        const coincideBusqueda =
            reservacion.evento.toLowerCase().includes(texto) ||
            reservacion.salon.toLowerCase().includes(texto)

        const coincideEstado =
            filtroEstado.value === 'todos' ||
            reservacion.estado === filtroEstado.value

        return coincideBusqueda && coincideEstado
    })
})
// Traducir los estados
function textoEstado(estado) {
    return estado === 'activa' ? 'Activa' : 'Cancelada'
}

// Cargar información al abrir la pantalla
onMounted(() => {
    cargarReservaciones()
})
</script>

<style scoped>
.pagina-reservaciones {
    width: 100%;
}

.encabezado-pagina {
    margin-bottom: 28px;
}

.encabezado-pagina h1 {
    font-size: 23px;
    margin: 0 0 8px;
}

.encabezado-pagina p {
    color: #8792a2;
    font-size: 14px;
    margin: 0;
}

.barra-filtros {
    display: flex;
    justify-content: space-between;
    gap: 15px;
    margin-bottom: 20px;
}

.barra-filtros input,
.barra-filtros select {
    padding: 12px 14px;
    border: 1px solid #dce3ec;
    border-radius: 8px;
    background: #ffffff;
    color: #354254;
    font-size: 13px;
}

.barra-filtros input {
    flex: 1;
}

.tabla-contenedor {
    background: #ffffff;
    border: 1px solid #e5e9ef;
    border-radius: 12px;
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    text-align: left;
}

th {
    background: #f8f9fb;
    color: #8792a2;
    font-size: 12px;
    font-weight: 600;
}

th,
td {
    padding: 17px 20px;
    border-bottom: 1px solid #edf0f4;
    white-space: nowrap;
}

td {
    font-size: 13px;
    color: #52647a;
}

td strong {
    color: #354254;
}

.estado {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
}

.estado.activa {
    background: #e9f6ef;
    color: #32845b;
}

.estado.cancelada {
    background: #fcebea;
    color: #b94a48;
}

.sin-resultados {
    text-align: center;
    padding: 35px;
    color: #8792a2;
}
</style>

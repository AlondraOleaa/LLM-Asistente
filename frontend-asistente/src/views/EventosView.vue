<template>
    <section class="pagina-eventos">
        <div class="encabezado-pagina">
            <div>
                <h1>Eventos académicos</h1>
                <p>Consulta y administra los eventos registrados en el sistema.</p>
            </div>
        </div>

        <div class="barra-filtros">
            <div class="buscador">
                <input v-model="busqueda" type="text" placeholder="Buscar evento..." />
            </div>

            <select v-model="filtroEstado">
                <option value="todos">Todos los estados</option>
                <option value="pendiente">Pendientes</option>
                <option value="confirmado">Confirmados</option>
                <option value="cancelado">Cancelados</option>
            </select>
        </div>

        <div class="tabla-contenedor">
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Evento</th>
                        <th>Responsable</th>
                        <th>Asistentes</th>
                        <th>Salón</th>
                        <th>Estado</th>
                    </tr>
                </thead>

                <tbody>
                    <tr v-if="eventosFiltrados.length === 0">
                        <td colspan="6" class="sin-resultados">
                            No se encontraron eventos.
                        </td>
                    </tr>

                    <tr v-for="evento in eventosFiltrados" :key="evento.id_evento">
                        <td>{{ evento.id_evento }}</td>
                        <td>
                            <strong>{{ evento.nombre }}</strong>
                            <small>{{ formatearFecha(evento.fecha_inicio) }}</small>
                        </td>
                        <td>{{ evento.responsable }}</td>
                        <td>{{ evento.cantidad_asistentes }}</td>
                        <td>
                            <span v-if="evento.salon">{{ evento.salon }}</span>
                            <span v-else class="sin-asignar">Sin asignar</span>
                        </td>
                        <td>
                            <span class="estado" :class="evento.estado">
                                {{ textoEstado(evento.estado) }}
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
import { obtenerEventos } from '../servicios/eventos'

const busqueda = ref('')
const filtroEstado = ref('todos')
const eventos = ref([])

// Consultar los eventos desde la base de datos
async function cargarEventos() {
    try {
        eventos.value = await obtenerEventos()
    } catch (error) {
        console.error('No fue posible cargar los eventos:', error)
    }
}

// Mostrar la fecha de inicio de la reservación
function formatearFecha(fecha) {
    if (!fecha) return 'Sin fecha asignada'

    const fechaLocal = new Date(fecha)

    return fechaLocal.toLocaleDateString('es-MX', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        timeZone: 'America/Mazatlan'
    })
}

// Filtrar eventos por nombre y estado
const eventosFiltrados = computed(() => {
    return eventos.value.filter(evento => {
        const coincideBusqueda = evento.nombre
            .toLowerCase()
            .includes(busqueda.value.toLowerCase())

        const coincideEstado =
            filtroEstado.value === 'todos' ||
            evento.estado === filtroEstado.value

        return coincideBusqueda && coincideEstado
    })
})

// Traducir los estados para mostrarlos
function textoEstado(estado) {
    const estados = {
        pendiente: 'Pendiente',
        confirmado: 'Confirmado',
        cancelado: 'Cancelado'
    }

    return estados[estado] || estado
}

// Cargar información al abrir la pantalla
onMounted(() => {
    cargarEventos()
})

</script>

<style scoped>
.pagina-eventos {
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

.buscador {
    flex: 1;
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
    width: 100%;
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

td strong,
td small {
    display: block;
}

td strong {
    color: #354254;
    margin-bottom: 5px;
}

td small {
    color: #9aa4b2;
    font-size: 11px;
}

.sin-asignar {
    color: #b7791f;
}

.estado {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
}

.estado.confirmado {
    background: #e9f6ef;
    color: #32845b;
}

.estado.pendiente {
    background: #fff5df;
    color: #a87519;
}

.estado.cancelado {
    background: #fcebea;
    color: #b94a48;
}

.sin-resultados {
    text-align: center;
    padding: 35px;
    color: #8792a2;
}
</style>

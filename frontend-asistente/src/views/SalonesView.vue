<template>
    <section class="pagina-salones">
        <div class="encabezado-pagina">
            <div>
                <h1>Salones</h1>
                <p>Consulta los espacios disponibles para eventos académicos.</p>
            </div>
        </div>

        <div class="barra-filtros">
            <input v-model="busqueda" type="text" placeholder="Buscar salón..." />

            <select v-model="filtroEstado">
                <option value="todos">Todos los salones</option>
                <option value="activo">Activos</option>
                <option value="inactivo">Inactivos</option>
            </select>
        </div>

        <div class="tabla-contenedor">
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Nombre del salón</th>
                        <th>Ubicación</th>
                        <th>Capacidad</th>
                        <th>Equipamiento</th>
                        <th>Estado</th>
                    </tr>
                </thead>

                <tbody>
                    <tr v-if="salonesFiltrados.length === 0">
                        <td colspan="6" class="sin-resultados">
                            No se encontraron salones.
                        </td>
                    </tr>

                    <tr v-for="salon in salonesFiltrados" :key="salon.id_salon">
                        <td>{{ salon.id_salon }}</td>
                        <td><strong>{{ salon.nombre }}</strong></td>
                        <td>{{ salon.ubicacion }}</td>
                        <td>{{ salon.capacidad }} personas</td>
                        <td>{{ salon.equipamiento.join(', ') || 'Sin equipamiento registrado' }}</td>
                        <td>
                            <span class="estado" :class="salon.activo ? 'activo' : 'inactivo'">
                                {{ salon.activo ? 'Activo' : 'Inactivo' }}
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
import { obtenerSalones } from '../servicios/salones'

const busqueda = ref('')
const filtroEstado = ref('todos')
const salones = ref([])

// Obtener los salones desde la base de datos
async function cargarSalones() {
    try {
        salones.value = await obtenerSalones()
    } catch (error) {
        console.error('No fue posible cargar los salones:', error)
    }
}

// Ejecutar la consulta al abrir la pantalla
onMounted(() => {
    cargarSalones()
})

// Aplicar los filtros de búsqueda y estado
const salonesFiltrados = computed(() => {
    return salones.value.filter(salon => {
        const texto = busqueda.value.toLowerCase()

        const coincideBusqueda =
            salon.nombre.toLowerCase().includes(texto) ||
            salon.ubicacion.toLowerCase().includes(texto)

        const coincideEstado =
            filtroEstado.value === 'todos' ||
            (filtroEstado.value === 'activo' && salon.activo) ||
            (filtroEstado.value === 'inactivo' && !salon.activo)

        return coincideBusqueda && coincideEstado
    })
})
</script>

<style scoped>
.pagina-salones {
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

.estado.activo {
    background: #e9f6ef;
    color: #32845b;
}

.estado.inactivo {
    background: #fcebea;
    color: #b94a48;
}

.sin-resultados {
    text-align: center;
    padding: 35px;
    color: #8792a2;
}
</style>

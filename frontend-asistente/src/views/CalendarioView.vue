<template>
    <section class="pagina-calendario">
        <div class="panel-calendario">
            <div class="encabezado-calendario">
                <div>
                    <h1>Calendario académico</h1>
                    <p>Consulta los eventos y actividades programadas.</p>
                </div>

                <button class="boton-hoy" @click="irAHoy">
                    Hoy
                </button>
            </div>

            <div class="controles-mes">
                <button @click="cambiarMes(-1)">‹</button>
                <h2>{{ nombreMes }} {{ anio }}</h2>
                <button @click="cambiarMes(1)">›</button>
            </div>

            <div class="calendario">
                <div v-for="dia in diasSemana" :key="dia" class="nombre-dia">
                    {{ dia }}
                </div>

                <button v-for="(dia, indice) in diasCalendario" :key="indice" class="celda-dia" :class="{
                    'otro-mes': !dia.esMesActual,
                    'seleccionado': dia.fecha === fechaSeleccionada,
                    'es-hoy': dia.fecha === fechaHoy
                }" @click="seleccionarDia(dia)">
                    <span>{{ dia.numero }}</span>
                    <span v-if="dia.tieneEvento" class="indicador-evento"></span>
                </button>
            </div>


            <div class="eventos-dia">
                <h3>Eventos del día</h3>
                <p class="fecha-eventos">{{ fechaSeleccionada }}</p>

                <div v-if="eventosDelDia.length === 0" class="sin-eventos">
                    No hay eventos para esta fecha.
                </div>

                <div v-else class="lista-eventos">
                    <div v-for="evento in eventosDelDia" :key="evento.id_evento" class="tarjeta-evento">
                        <div>
                            <h4>{{ evento.nombre }}</h4>
                            <p>{{ evento.salon || 'Sin salón asignado' }}</p>
                            <small>
                                {{ evento.responsable }} ·
                                {{ evento.cantidad_asistentes }} asistentes
                            </small>
                        </div>

                        <span class="hora-evento">
                            {{ new Date(evento.fecha_inicio).toLocaleTimeString('es-MX', {
                                hour: '2-digit',
                                minute: '2-digit',
                                hour12: false,
                                timeZone: 'America/Mazatlan'
                            }) }}
                        </span>
                    </div>
                </div>
            </div>

        </div>

        <div class="panel-chat">
            <div class="encabezado-chat">
                <div class="icono-asistente">✦</div>
                <div>
                    <h2>Asistente académico</h2>
                    <p>Organiza tus eventos mediante conversación</p>
                </div>
                <span class="estado-conexion"></span>
            </div>

            <details class="panel-config">
                <summary>Configuración y herramientas MCP</summary>

                <div class="panel-config-contenido">
                    <p v-if="!configuracion" class="config-error">
                        No se pudo consultar la configuración. Verifica que FastAPI esté funcionando.
                    </p>

                    <template v-else>
                        <p><strong>Modelo local:</strong> {{ configuracion.modelo }}</p>
                        <p><strong>API del LLM:</strong> {{ configuracion.url_llm }}</p>
                        <p><strong>Servidor MCP:</strong> {{ configuracion.url_mcp }}</p>

                        <p v-if="configuracion.error" class="config-error">
                            {{ configuracion.error }}
                        </p>

                        <p v-else><strong>Herramientas MCP descubiertas:</strong></p>
                        <ul v-if="!configuracion.error">
                            <li v-for="herramienta in configuracion.herramientas" :key="herramienta.nombre">
                                <strong>{{ herramienta.nombre }}</strong>: {{ herramienta.descripcion }}
                            </li>
                        </ul>
                    </template>
                </div>
            </details>

            <div class="contenido-chat">
                <div v-if="mensajes.length === 0" class="mensaje-asistente">
                    ¡Hola! Soy tu asistente académico. ¿En qué puedo ayudarte hoy?
                </div>

                <div v-for="(elemento, indice) in mensajes" :key="indice">

                    <!-- Mensajes normales -->
                    <div v-if="elemento.tipo !== 'depuracion'" class="mensaje-contenedor" :class="elemento.tipo">
                        <div class="burbuja-mensaje">
                            {{ elemento.texto }}
                        </div>
                    </div>

                    <!-- Información de depuración -->
                    <div v-else-if="elemento.tipo === 'depuracion' && elemento.detalles.length > 0"
                        class="mensaje-contenedor depuracion">
                        <div class="burbuja-mensaje">
                            <p>Depuración del asistente</p>

                            <div v-for="(detalle, i) in elemento.detalles" :key="i" class="detalle-depuracion">
                                <p>
                                    Herramienta:
                                    {{ detalle.herramienta }}
                                </p>

                                <p>Argumentos enviados:</p>
                                <pre>{{ JSON.stringify(detalle.argumentos, null, 2) }}</pre>

                                <p>Resultado MCP:</p>
                                <pre>{{ detalle.resultado }}</pre>
                            </div>
                        </div>
                    </div>

                </div>

                <div v-if="cargando" class="mensaje-asistente">
                    Estoy pensando...
                </div>

                <div v-if="mensajes.length === 0" class="sugerencias">
                    <p>Puedes pedirme cosas como:</p>
                    <button @click="mensaje = 'Registra un evento académico'">
                        Registrar un evento académico
                    </button>
                    <button @click="mensaje = 'Consulta los salones disponibles'">
                        Consultar salones disponibles
                    </button>
                    <button @click="mensaje = 'Consulta mis reservaciones'">
                        Consultar mis reservaciones
                    </button>
                </div>



                <form class="entrada-chat" @submit.prevent="enviarMensajeChat">
                    <input v-model="mensaje" type="text" placeholder="Escribe tu mensaje..." :disabled="cargando" />

                    <button type="submit" :disabled="!mensaje.trim() || cargando">
                        ↑
                    </button>
                </form>

            </div>
        </div>
    </section>
</template>

<script setup>

import { ref, computed, onMounted } from 'vue'
import { enviarMensaje as consultarAsistente } from '../servicios/chat'
import { obtenerEventos } from '../servicios/eventos'
import { obtenerConfiguracion } from '../servicios/configuracion'

const hoy = new Date()

const fechaHoy = formatoFecha(hoy)
const fechaSeleccionada = ref(fechaHoy)
const fechaActual = ref(new Date(hoy.getFullYear(), hoy.getMonth(), 1))

const eventos = ref([])
const mensaje = ref('')
const mensajes = ref([])
const conversacionId = ref(null)
const depuracion = ref([])
const cargando = ref(false)
const configuracion = ref(null)

function formatoFecha(fecha) {
    const anio = fecha.getFullYear()
    const mes = String(fecha.getMonth() + 1).padStart(2, '0')
    const dia = String(fecha.getDate()).padStart(2, '0')

    return `${anio}-${mes}-${dia}`
}
// Consultar los eventos registrados
async function cargarEventos() {
    try {
        eventos.value = await obtenerEventos()
    } catch (error) {
        console.error('No fue posible cargar los eventos:', error)
    }
}

const nombreMes = computed(() =>
    fechaActual.value.toLocaleDateString('es-MX', { month: 'long' })
)

const anio = computed(() => fechaActual.value.getFullYear())

const diasCalendario = computed(() => {
    const anio = fechaActual.value.getFullYear()
    const mes = fechaActual.value.getMonth()

    const primerDia = new Date(anio, mes, 1)
    const desplazamiento = (primerDia.getDay() + 6) % 7
    const inicio = new Date(anio, mes, 1 - desplazamiento)

    return Array.from({ length: 42 }, (_, indice) => {
        const fecha = new Date(inicio)
        fecha.setDate(inicio.getDate() + indice)

        return {
            numero: fecha.getDate(),
            fecha: formatoFecha(fecha),
            esMesActual: fecha.getMonth() === mes,
            tieneEvento: eventos.value.some(evento =>
                evento.fecha_inicio &&
                evento.fecha_inicio.slice(0, 10) === formatoFecha(fecha)
            )
        }
    })
})
// Obtener los eventos de la fecha seleccionada
const eventosDelDia = computed(() => {
    return eventos.value.filter(evento =>
        evento.fecha_inicio &&
        evento.fecha_inicio.slice(0, 10) === fechaSeleccionada.value
    )
})

function cambiarMes(cantidad) {
    fechaActual.value = new Date(
        fechaActual.value.getFullYear(),
        fechaActual.value.getMonth() + cantidad,
        1
    )
}

function irAHoy() {
    fechaActual.value = new Date(hoy.getFullYear(), hoy.getMonth(), 1)
    fechaSeleccionada.value = fechaHoy
}

function seleccionarDia(dia) {
    fechaSeleccionada.value = dia.fecha

    if (!dia.esMesActual) {
        const fecha = new Date(`${dia.fecha}T12:00:00`)
        fechaActual.value = new Date(fecha.getFullYear(), fecha.getMonth(), 1)
    }
}

// Consultar la configuración efectiva y las herramientas MCP
async function cargarConfiguracion() {
    try {
        configuracion.value = await obtenerConfiguracion()
    } catch (error) {
        configuracion.value = null
    }
}

// Cargar eventos y configuración al abrir el calendario
onMounted(() => {
    cargarEventos()
    cargarConfiguracion()
})

async function enviarMensajeChat() {
    const texto = mensaje.value.trim()

    if (!texto || cargando.value) return

    mensajes.value.push({
        tipo: 'usuario',
        texto
    })

    mensaje.value = ''
    cargando.value = true

    try {
        const respuesta = await consultarAsistente(
            texto,
            conversacionId.value
        )

        conversacionId.value = respuesta.conversacion_id
        mensajes.value.push({
            tipo: 'depuracion',
            detalles: respuesta.depuracion || []
        })

        mensajes.value.push({
            tipo: 'asistente',
            texto: respuesta.respuesta
        })
        // Actualizar los eventos del calendario
        await cargarEventos()
    } catch (error) {
        mensajes.value.push({
            tipo: 'error',
            texto: 'No pude comunicarme con el servidor. Verifica que FastAPI esté funcionando.'
        })
    } finally {
        cargando.value = false
    }
}
</script>

<style scoped>
.pagina-calendario {
    display: grid;
    grid-template-columns: 1.15fr 0.85fr;
    gap: 24px;
    height: calc(100vh - 130px);
    min-height: 600px;
}

.panel-calendario,
.panel-chat {
    background: #ffffff;
    border: 1px solid #e5e9ef;
    border-radius: 12px;
    min-width: 0;
}

.panel-calendario {
    padding: 28px;
}

.encabezado-calendario,
.controles-mes,
.encabezado-chat {
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.encabezado-calendario h1 {
    font-size: 22px;
    margin: 0 0 8px;
}

.encabezado-calendario p,
.encabezado-chat p {
    color: #8792a2;
    font-size: 13px;
    margin: 0;
}

.boton-hoy {
    background: #ffffff;
    border: 1px solid #dce3ec;
    border-radius: 7px;
    padding: 9px 16px;
    color: #315b91;
    cursor: pointer;
}

.controles-mes {
    justify-content: center;
    gap: 24px;
    margin: 35px 0 22px;
}

.controles-mes h2 {
    font-size: 18px;
    text-transform: capitalize;
}

.controles-mes button {
    border: none;
    background: transparent;
    color: #52647a;
    font-size: 26px;
    cursor: pointer;
}

.calendario {
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    gap: 7px;
}

.nombre-dia {
    text-align: center;
    color: #8792a2;
    font-size: 12px;
    padding: 10px 0;
}

.celda-dia {
    min-height: 65px;
    border: 1px solid transparent;
    border-radius: 8px;
    background: #ffffff;
    color: #354254;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 7px;
}

.celda-dia:hover {
    background: #f2f6fb;
}

.celda-dia.otro-mes {
    color: #c3cad3;
}

.celda-dia.seleccionado {
    background: #eaf1fa;
    border-color: #8daed6;
    color: #315b91;
    font-weight: bold;
}

.celda-dia.es-hoy {
    font-weight: bold;
}

.indicador-evento {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: #477bb7;
}

.eventos-dia {
    border-top: 1px solid #edf0f4;
    margin-top: 28px;
    padding-top: 20px;
}

.eventos-dia h3 {
    font-size: 16px;
    margin: 0 0 6px;
}

.fecha-eventos {
    color: #8792a2;
    font-size: 12px;
}

.sin-eventos {
    background: #f7f8fa;
    color: #8792a2;
    padding: 18px;
    border-radius: 8px;
    font-size: 13px;
    text-align: center;
    margin-top: 15px;
}

.panel-chat {
    display: flex;
    flex-direction: column;
    overflow: hidden;
    height: 100%;
    min-height: 0;
}

.encabezado-chat {
    padding: 22px;
    border-bottom: 1px solid #edf0f4;
    justify-content: flex-start;
    gap: 13px;
}

.encabezado-chat h2 {
    font-size: 16px;
    margin: 0 0 5px;
}

.icono-asistente {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: #eaf1fa;
    color: #315b91;
    display: grid;
    place-items: center;
    font-size: 20px;
}

.estado-conexion {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #45ad78;
    margin-left: auto;
}

.panel-config {
    border-bottom: 1px solid #edf0f4;
    padding: 12px 22px;
    font-size: 13px;
    color: #455469;
}

.panel-config summary {
    cursor: pointer;
    color: #315b91;
    font-weight: 600;
}

.panel-config-contenido {
    max-height: 220px;
    overflow-y: auto;
    margin-top: 10px;
}

.panel-config-contenido p {
    margin: 0 0 6px;
}

.panel-config-contenido ul {
    margin: 0;
    padding-left: 18px;
}

.panel-config-contenido li {
    margin-bottom: 4px;
    line-height: 1.4;
}

.config-error {
    color: #b3402f;
}

.contenido-chat {
    flex: 1;
    min-height: 0;
    padding: 24px;
    display: flex;
    flex-direction: column;
    overflow-y: auto;
}

.mensaje-asistente {
    background: #f2f5f9;
    padding: 16px;
    border-radius: 4px 12px 12px 12px;
    color: #455469;
    font-size: 14px;
    line-height: 1.6;
    max-width: 90%;
}

.sugerencias {
    margin-top: 30px;
}

.sugerencias p {
    color: #8792a2;
    font-size: 13px;
}

.sugerencias button {
    display: block;
    width: 100%;
    text-align: left;
    margin-top: 10px;
    padding: 12px;
    background: #ffffff;
    border: 1px solid #e5e9ef;
    border-radius: 8px;
    color: #52647a;
    cursor: pointer;
}

.sugerencias button:hover {
    border-color: #8daed6;
    background: #f8fafd;
}

.entrada-chat {
    display: flex;
    gap: 10px;
    padding: 18px;
    border-top: 1px solid #edf0f4;
    flex-shrink: 0;
    background: #ffffff;
}

.entrada-chat input {
    flex: 1;
    min-width: 0;
    border: 1.5px solid #9aafc9;
    border-radius: 9px;
    padding: 13px;
    outline: none;
    font-size: 13px;
    background: #ffffff;
    transition: border-color 0.2s, box-shadow 0.2s;
}

.entrada-chat input:focus {
    border-color: #315b91;
    box-shadow: 0 0 0 3px rgba(49, 91, 145, 0.12);
}

.entrada-chat button {
    width: 42px;
    border: none;
    border-radius: 8px;
    background: #315b91;
    color: white;
    font-size: 20px;
    cursor: pointer;
}

.entrada-chat button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

@media (max-width: 900px) {
    .pagina-calendario {
        grid-template-columns: 1fr;
        height: auto;
    }

    .panel-chat {
        min-height: 500px;
    }
}

@media (max-width: 600px) {
    .panel-calendario {
        padding: 16px;
    }

    .celda-dia {
        min-height: 48px;
    }
}

.mensaje-contenedor {
    display: flex;
    margin-top: 18px;
}

.mensaje-contenedor.usuario {
    justify-content: flex-end;
}

.burbuja-mensaje {
    max-width: 85%;
    padding: 13px 16px;
    border-radius: 12px;
    font-size: 14px;
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.mensaje-contenedor.usuario .burbuja-mensaje {
    background: #315b91;
    color: #ffffff;
    border-bottom-right-radius: 4px;
}

.mensaje-contenedor.asistente .burbuja-mensaje {
    background: #f2f5f9;
    color: #455469;
    border-bottom-left-radius: 4px;
}

.mensaje-contenedor.error .burbuja-mensaje {
    background: #fff1f0;
    color: #b42318;
}

.lista-eventos {
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin-top: 15px;
}

.tarjeta-evento {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 15px;
    background: #f7f9fc;
    border: 1px solid #e5e9ef;
    border-left: 3px solid #477bb7;
    border-radius: 8px;
}

.tarjeta-evento h4 {
    margin: 0 0 6px;
    font-size: 14px;
    color: #354254;
}

.tarjeta-evento p {
    margin: 0 0 5px;
    font-size: 13px;
    color: #52647a;
}

.tarjeta-evento small {
    color: #8792a2;
    font-size: 12px;
}

.hora-evento {
    color: #315b91;
    font-size: 13px;
    font-weight: bold;
    white-space: nowrap;
}

/* Mensaje de depuración dentro del chat */
.mensaje-contenedor.depuracion {
    display: flex;
    justify-content: flex-start;
    margin: 10px 0;
}

.mensaje-contenedor.depuracion .burbuja-mensaje {
    width: 100%;
    max-width: 95%;
    padding: 14px 16px;
    background: #f1f5fa;
    border: 1px solid #dce5ef;
    border-radius: 12px;
    color: #354254;
    font-size: 12px;
    line-height: 1.5;
}

.mensaje-contenedor.depuracion .burbuja-mensaje>p:first-child {
    margin: 0 0 12px;
    color: #315b91;
    font-size: 13px;
    font-weight: 600;
}

.detalle-depuracion {
    padding-top: 10px;
    margin-top: 10px;
    border-top: 1px solid #dce5ef;
}

.detalle-depuracion p {
    margin: 8px 0 5px;
    color: #52647a;
    font-size: 12px;
}

.detalle-depuracion pre {
    margin: 0;
    padding: 9px 11px;
    background: #e7edf5;
    border-radius: 7px;
    color: #354254;
    font-family: monospace;
    font-size: 11px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    overflow-x: auto;
}
</style>

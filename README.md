# Asistente Académico — MCP y LLM local

Asistente de consola que usa un modelo de lenguaje **local** (Ollama) para decidir
cuándo y con qué parámetros llamar a las herramientas de un servidor **MCP**
propio. Las herramientas gestionan **eventos académicos y reservaciones de
salones** sobre una base de datos SQLite.

```
usuario -> cliente/chat -> LLM local (Ollama) -> llamada MCP -> herramienta
        -> LLM local -> respuesta al usuario
```

El LLM decide qué herramienta usar. No hay reglas `if/else` que reconozcan
preguntas específicas: el cliente solo le envía las definiciones de las
herramientas que descubre en el servidor.

## Contenido

1. [Herramientas MCP](#herramientas-mcp)
2. [Validaciones](#validaciones)
3. [Requisitos e instalación](#requisitos-e-instalación)
4. [Configuración](#configuración)
5. [Ejecución](#ejecución)
6. [Ejemplo de sesión](#ejemplo-de-sesión)
7. [Cómo funciona el flujo](#cómo-funciona-el-flujo)
8. [Interfaz web (opcional)](#interfaz-web-opcional)
9. [Evidencias](#evidencias)
10. [Estructura del proyecto](#estructura-del-proyecto)

## Herramientas MCP

Definidas en [servidor/herramientas.py](servidor/herramientas.py). Cada parámetro
tiene descripción en su esquema, que es lo que el LLM lee para llenarlo.

| Herramienta | Parámetros | Qué hace |
|---|---|---|
| `consultar_salones` | — | Lista los salones con capacidad, ubicación y equipamiento |
| `consultar_disponibilidad` | `fecha_inicio`, `fecha_fin`, `cantidad_asistentes` | Salones libres y con capacidad suficiente en ese horario |
| `registrar_evento` | `nombre`, `descripcion`, `responsable`, `cantidad_asistentes` | Crea un evento en estado `pendiente` |
| `reservar_salon` | `id_evento`, `id_salon`, `fecha_inicio`, `fecha_fin` | Reserva un salón y marca el evento como `confirmado` |
| `consultar_eventos` | — | Lista los eventos con su reservación activa, si la tienen |
| `consultar_reservaciones` | — | Reservaciones activas que todavía no han comenzado |
| `modificar_evento` | `id_evento`, `nombre`, `descripcion`, `responsable`, `cantidad_asistentes` | Edita un evento no cancelado |
| `cancelar_evento` | `id_evento` | Cancela el evento y su reservación activa |

Las fechas se envían en formato ISO 8601 **con zona horaria**, por ejemplo
`2026-12-01T10:00:00-07:00`. El sistema trabaja en `America/Mazatlan`.

## Validaciones

Las herramientas rechazan datos incorrectos con un mensaje claro. El cliente se
lo entrega al LLM como error y este se lo explica al usuario.

| Regla | Mensaje devuelto |
|---|---|
| Nombre o responsable vacío | `El campo 'nombre del evento' es obligatorio.` |
| Asistentes no numérico | `El campo 'cantidad de asistentes' debe ser un número entero.` |
| Asistentes cero o negativo | `El campo 'cantidad de asistentes' debe ser mayor que cero.` |
| Fecha con formato inválido | `Las fechas deben tener un formato válido.` |
| Fecha sin zona horaria | `Las fechas deben incluir su zona horaria.` |
| Inicio en el pasado | `La fecha de inicio no puede ser anterior a la fecha actual.` |
| Fin no posterior al inicio | `La fecha de finalización debe ser posterior a la de inicio.` |
| Evento inexistente | `El evento seleccionado no existe.` |
| Evento cancelado | `No se puede reservar un evento cancelado.` |
| Evento ya confirmado | `El evento ya tiene una reservación confirmada.` |
| Salón inexistente o inactivo | `El salón seleccionado no existe.` / `... está inactivo.` |
| Capacidad insuficiente | `El salón no tiene capacidad suficiente para los asistentes del evento.` |
| Horario ocupado | `El salón ya tiene una reservación en ese horario.` |

`reservar_salon` revisa todo dentro de una transacción `BEGIN IMMEDIATE`, así dos
reservaciones simultáneas no pueden ocupar el mismo salón y horario.

## Requisitos e instalación

- Python 3.10 o superior (probado con 3.14)
- [Ollama](https://ollama.com) instalado
- Node.js, solo si quieres la interfaz web opcional

```bash
git clone https://github.com/AlondraOleaa/LLM-Asistente.git
cd LLM-Asistente
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Descargar el modelo local (el modelo debe soportar *tool calling*):

```bash
ollama pull qwen3:4b
```

Crear la base de datos con los 5 salones y algunos eventos de ejemplo.
**Ejecútalo una sola vez**: los eventos se vuelven a insertar si repites el
comando. Para empezar de cero, borra `datos/asistente_academico.db` y vuelve a
ejecutarlo.

```bash
python -m baseDatos.datos_iniciales
```

Salones de prueba: `Aula EB01` (40), `Aula EB02` (40), `Aula EC01` (30),
`Aula CC01` (25) y `Aula CCDM` (28 personas).

## Configuración

La dirección del servidor MCP, la URL de Ollama y el nombre del modelo **no están
fijos en el código**. Se resuelven en [configuracion.py](configuracion.py), y el
último origen de la lista gana:

| Prioridad | Origen |
|---|---|
| 1 (menor) | Valores por defecto del código |
| 2 | Archivo `config.json` (o el indicado en `ASISTENTE_CONFIG`) |
| 3 (mayor) | Variables de entorno |

| Clave en `config.json` | Variable de entorno | Valor por defecto |
|---|---|---|
| `mcp.scheme` | `MCP_SCHEME` | `http` |
| `mcp.host` | `MCP_HOST` | `127.0.0.1` |
| `mcp.port` | `MCP_PORT` | `8000` |
| `mcp.path` | `MCP_PATH` | `/mcp` |
| `llm.baseUrl` | `LLM_BASE_URL` | `http://localhost:11434` |
| `llm.model` | `LLM_MODEL` | `qwen3:4b` |

Para personalizar, copia la plantilla y edítala ([config.example.json](config.example.json)):

```bash
cp config.example.json config.json
```

```json
{
  "mcp": { "scheme": "http", "host": "127.0.0.1", "port": 8000, "path": "/mcp" },
  "llm": { "provider": "ollama", "baseUrl": "http://localhost:11434", "model": "qwen3:4b" }
}
```

`config.json` no se sube al repositorio. Las variables de entorno se pasan al
ejecutar o con `export`; el archivo [.env.example](.env.example) solo lista sus
nombres y **no se carga automáticamente**:

```bash
MCP_PORT=9000 LLM_MODEL=qwen2.5:7b python -m servidor.principal
```

El servidor y el cliente leen la misma configuración, así que deben ejecutarse
con los mismos valores.

## Ejecución

Se usan dos terminales, ambas con el entorno virtual activado
(`source .venv/bin/activate`).

**1. Iniciar Ollama** (si no está corriendo): `ollama serve`

**2. Terminal 1 — servidor MCP:**

```bash
python -m servidor.principal
```

Muestra la URL en la que escucha, por ejemplo `URL MCP: http://127.0.0.1:8000/mcp`.
Para comprobar que responde, abre `http://127.0.0.1:8000/` en el navegador
(muestra un mensaje de servicio activo) o ejecuta una petición MCP real:

```bash
curl -i -X POST http://127.0.0.1:8000/mcp -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"prueba","version":"1.0"}}}'
```

Debe responder `HTTP/1.1 200 OK` con `"serverInfo":{"name":"Asistente Academico"...}`.
Abrir `/mcp` directamente en el navegador devuelve `406 Not Acceptable`: es lo
esperado, porque un navegador no habla el protocolo MCP.

**3. Terminal 2 — chat:**

```bash
python -m cliente.principal
```

Al iniciar, el chat muestra la configuración efectiva y las herramientas
descubiertas. Escribe tus consultas en español; puedes hacer varias en la misma
sesión y el historial se conserva. Escribe `salir` para terminar. Para empezar
una **conversación nueva**, sal y vuelve a ejecutar el comando.

## Ejemplo de sesión

Salida real, abreviada donde aparece `[...]`:

```
Configuración efectiva
Modelo local: qwen3:4b
API del LLM: http://localhost:11434/api/chat
Servidor MCP: http://127.0.0.1:8000/mcp

Herramientas MCP descubiertas:
- consultar_salones: Consulta los salones registrados en el sistema
- registrar_evento: Registra un nuevo evento académico en el sistema.
[...]

Tú: ¿Qué salones tienen capacidad para 35 personas?

[LLM] Enviando conversación y herramientas al modelo...
[LLM] El modelo solicita la herramienta: consultar_salones

--- LLAMADA MCP ---
Herramienta: consultar_salones
Argumentos: {}
Estado: correcto
Resultado MCP: {"id_salon": 1, "nombre": "Aula EB01", "capacidad": 40, [...]}
-------------------

[LLM] Enviando el resultado de la herramienta al modelo...

Asistente: Los salones que tienen capacidad para 35 personas son "Aula EB01"
y "Aula EB02", ambos con una capacidad máxima de 40 personas.
```

Cada consulta muestra el nombre de la herramienta, los argumentos que decidió el
LLM, el estado y el resultado de la llamada MCP real, antes de la respuesta final.

## Cómo funciona el flujo

Está implementado en `responder()` de [cliente/conversacion.py](cliente/conversacion.py):

1. **Descubrimiento:** el cliente se conecta al servidor MCP y llama a
   `list_tools` al iniciar.
2. **Primera llamada al LLM:** envía el historial y las herramientas en el
   formato de Ollama (`/api/chat`).
3. **Solicitud del modelo:** el LLM responde con `tool_calls` indicando
   herramienta y argumentos.
4. **Llamada MCP real:** el cliente ejecuta `call_tool` y muestra nombre,
   argumentos y resultado.
5. **Mensaje `tool`:** agrega el resultado al historial con `role: "tool"`,
   marcado como éxito o como error.
6. **Segunda llamada al LLM:** el modelo interpreta el resultado y responde. Si
   pide más herramientas, se repite desde el paso 3 hasta recibir una respuesta
   sin `tool_calls`.

## Interfaz web (opcional)

Además del chat de consola hay una interfaz Vue que usa el mismo asistente a
través de una API FastAPI ([servidor/api.py](servidor/api.py)). Con el servidor
MCP y Ollama activos, en dos terminales más:

```bash
uvicorn servidor.api:app --reload --port 8001
```

```bash
cd frontend-asistente
npm install
npm run dev
```

Abre `http://localhost:5173`. El frontend espera la API en el puerto 8001.

## Evidencias

Las evidencias solicitadas se entregan en el documento PDF adjunto:

1. Servidor MCP iniciado y accesible en su URL.
2. Cliente mostrando el modelo, la URL del LLM y la URL del servidor MCP.
3. Descubrimiento de herramientas MCP.
4. Conversación en la que el modelo solicita una herramienta, el cliente hace la
   llamada MCP y el modelo responde con base en el resultado.
5. Caso de validación o error controlado.

## Estructura del proyecto

```
configuracion.py        Configuración (archivo JSON + variables de entorno)
config.example.json     Plantilla de configuración
.env.example            Nombres de las variables de entorno
servidor/
  principal.py          Servidor MCP (transporte HTTP)
  herramientas.py       Herramientas MCP
  validaciones.py       Reglas de validación
  api.py                API FastAPI para la interfaz web
cliente/
  cliente_mcp.py        Conexión al servidor MCP
  cliente_ollama.py     Conexión al LLM local
  conversacion.py       Ciclo LLM <-> herramientas y chat de consola
  principal.py          Punto de entrada del chat
baseDatos/              Estructura SQL, conexión y datos iniciales
datos/                  Base de datos SQLite (se genera localmente)
frontend-asistente/     Interfaz Vue (opcional)
```

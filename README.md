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

Crear la base de datos y cargar los datos iniciales (5 salones y 2 eventos de
ejemplo, ver tablas abajo). El script se puede repetir sin duplicar datos.
Para empezar de cero, borra `datos/asistente_academico.db` y vuelve a
ejecutarlo.

```bash
python -m baseDatos.datos_iniciales
```

### Datos iniciales

**Salones** (todos activos):

| ID | Salón | Capacidad | Ubicación | Equipamiento |
|---|---|---|---|---|
| 1 | Aula EB01 | 40 | Edificio B | Proyector, pizarrón, aire acondicionado, internet, computadora para el profesor |
| 2 | Aula EB02 | 40 | Edificio B | Proyector, pizarrón, aire acondicionado, internet, computadora para el profesor |
| 3 | Aula EC01 | 30 | Edificio C | Proyector, pizarrón, aire acondicionado, internet, computadora para el profesor |
| 4 | Aula CC01 | 25 | Edificio Centro de Cómputo | Proyector, pizarrón, aire acondicionado, internet, computadora para el profesor |
| 5 | Aula CCDM | 28 | Edificio Centro de Cómputo | Proyector, micrófono, bocinas, aire acondicionado, internet, computadoras para estudiantes (incluye sistema operativo iOS) |

**Eventos de ejemplo** (estado `pendiente`, sin reservación):

| Evento | Responsable | Asistentes |
|---|---|---|
| Conferencia de Inteligencia Artificial | Alondra Olea | 45 |
| Taller de Python para principiantes | Departamento de Sistemas | 25 |

## Configuración

La dirección del servidor MCP, la URL de Ollama y el modelo no están fijos en el
código. Se cambian en `config.json` (cópialo desde
[config.example.json](config.example.json)) o con variables de entorno
(`MCP_HOST`, `MCP_PORT`, `MCP_PATH`, `LLM_BASE_URL`, `LLM_MODEL`):

```bash
cp config.example.json config.json
```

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
descubiertas.

## Uso del chat

Escribe tus consultas en español, una tras otra. Para terminar, escribe `salir`.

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

Transcripciones de una ejecución real. Donde aparece `[...]` se abrevió una
salida larga.

### 1. Servidor MCP iniciado y accesible en su URL

```
$ python -m servidor.principal
Servidor MCP del Asistente Académico iniciado
URL MCP: http://127.0.0.1:8000/mcp
INFO:     Started server process [22664]
INFO:     Waiting for application startup.
[11/28/26 03:39:54] INFO     StreamableHTTP session manager started
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

Al abrir `http://127.0.0.1:8000` en el navegador:

```
Servicio MCP - Asistente Académico (activo).
```

### 2. Cliente mostrando el modelo, la URL del LLM y la URL del servidor MCP

```
$ python -m cliente.principal

Configuración efectiva
Modelo local: qwen3:4b
API del LLM: http://localhost:11434/api/chat
Servidor MCP: http://127.0.0.1:8000/mcp
```

### 3. Cliente descubriendo las herramientas MCP

```
Herramientas MCP descubiertas:
- consultar_salones: Consulta los salones registrados en el sistema
- registrar_evento: Registra un nuevo evento académico en el sistema.
- reservar_salon: Reserva un salón para un evento académico.
- consultar_eventos: Consulta los eventos registrados y sus reservaciones.
- consultar_reservaciones: Consulta las reservaciones activas cuya fecha de inicio
- modificar_evento: Modifica la información de un evento académico.
- cancelar_evento: Cancela un evento académico y su reservación activa, si existe.
- consultar_disponibilidad: Consulta los salones disponibles para una fecha,

Asistente académico iniciado.
Escribe 'salir' para terminar.
```

### 4. Conversación con llamada MCP y respuesta final basada en su resultado

**Registrar un evento**

```
Tú: Registra un evento llamado Taller de Python, responsable Ana Pérez, para 20 asistentes

[LLM] Enviando conversación y herramientas al modelo...
[LLM] El modelo solicita la herramienta: registrar_evento

--- LLAMADA MCP ---
Herramienta: registrar_evento
Argumentos: {'nombre': 'Taller de Python', 'descripcion': '', 'responsable': 'Ana Pérez', 'cantidad_asistentes': 20}
Estado: correcto
Resultado MCP: {
  "mensaje": "Evento registrado correctamente.",
  "id_evento": 11,
  "nombre": "Taller de Python",
  "estado": "pendiente"
}
-------------------

[LLM] Enviando el resultado de la herramienta al modelo...

Asistente: El evento "Taller de Python" se ha registrado correctamente con el ID 11. Está pendiente de confirmación. La responsable es Ana Pérez y se espera a 20 asistentes. ¿Necesitas reservar un salón para este evento?
```

**Consultar eventos de un responsable**

```
Tú: Quisiera saber los eventos realizados por el responsable llamado Kevin Samano

[LLM] Enviando conversación y herramientas al modelo...
[LLM] El modelo solicita la herramienta: consultar_eventos

--- LLAMADA MCP ---
Herramienta: consultar_eventos
Argumentos: {}
Estado: correcto
Resultado MCP: {
  "id_evento": 1,
  "nombre": "Conferencia de Inteligencia Artificial",
  "descripcion": "Conferencia sobre aplicaciones de inteligencia artificial.",
  "responsable": "Alondra Olea",
  "cantidad_asistentes": 45,
  "estado": "pendiente",
  "fecha_creacion": "2026-11-18T21:33:04-07:00",
  "reservacion": null
}
[...]
-------------------

[LLM] Enviando el resultado de la herramienta al modelo...

Asistente: El responsable **Kevin Samano** tiene un evento confirmado con los siguientes detalles:

- **Nombre**: Aprendiendo a colorear
- **Descripción**: Dibujemos todos felices
- **Cantidad de asistentes**: 10
- **Estado**: Confirmado
- **Salón asignado**: Aula EB02
- **Fecha de inicio**: 2026-11-27T13:00:00-07:00
- **Fecha de fin**: 2026-11-27T14:00:00-07:00

No se encontraron otros eventos registrados con el responsable "Kevin Samano". 😊
```

### 5. Caso de validación o error controlado

El evento 1 tiene 45 asistentes y el salón 1 tiene capacidad para 40, así que la
herramienta rechaza la reservación:

```
Tú: Reserva el salón 1 para el evento 1 el 5 de diciembre de 2026 de 10:00 a 12:00

[LLM] Enviando conversación y herramientas al modelo...
[LLM] El modelo solicita la herramienta: reservar_salon

--- LLAMADA MCP ---
Herramienta: reservar_salon
Argumentos: {'id_evento': 1, 'id_salon': 1, 'fecha_inicio': '2026-12-05T10:00:00-07:00', 'fecha_fin': '2026-12-05T12:00:00-07:00'}
Estado: error
Resultado MCP: Error executing tool reservar_salon: El salón no tiene capacidad suficiente para los asistentes del evento.
-------------------

[LLM] Enviando el resultado de la herramienta al modelo...

Asistente: Lo sentimos, el salón 1 no tiene capacidad suficiente para los asistentes del evento 1. Por favor, verifique la cantidad de personas esperadas para el evento o seleccione otro salón con capacidad adecuada.
```

## Estructura del proyecto

El proyecto tiene tres partes que se comunican entre sí: el **servidor MCP**
(las herramientas), el **cliente** (el chat con el LLM) y la **base de datos**.

```
asistente-academico/
├── servidor/                    Servidor MCP
│   ├── principal.py             Arranca el servidor por HTTP
│   ├── herramientas.py          Las 8 herramientas MCP
│   ├── validaciones.py          Reglas de validación de los datos
│   └── api.py                   API para la interfaz web (opcional)
│
├── cliente/                     Chat con el LLM local
│   ├── principal.py             Punto de entrada: python -m cliente.principal
│   ├── conversacion.py          Ciclo LLM <-> herramientas y chat de consola
│   ├── cliente_mcp.py           Conexión al servidor MCP
│   └── cliente_ollama.py        Conexión a Ollama
│
├── baseDatos/                   Base de datos SQLite
│   ├── estructura.sql           Tablas: salones, eventos, reservaciones
│   ├── conexion.py              Conexión y creación de la base
│   └── datos_iniciales.py       Salones y eventos de ejemplo
│
├── datos/                       Archivo .db (se genera localmente)
├── frontend-asistente/          Interfaz web en Vue (opcional)
│
├── configuracion.py             Lee config.json y variables de entorno
├── config.example.json          Plantilla de configuración
├── .env.example                 Nombres de las variables de entorno
└── requirements.txt             Dependencias de Python
```

| Parte | Carpeta | Qué hace |
|---|---|---|
| Servidor MCP | `servidor/` | Expone las herramientas por HTTP y valida los datos |
| Cliente | `cliente/` | Conecta al usuario, al LLM y al servidor MCP |
| Base de datos | `baseDatos/` y `datos/` | Guarda salones, eventos y reservaciones |
| Interfaz web | `frontend-asistente/` | Alternativa gráfica al chat de consola |

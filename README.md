# Asistente académico con MCP y un LLM local

Asistente de consola que usa un modelo de lenguaje local (Ollama) para decidir
cuándo invocar herramientas expuestas por un servidor **MCP** propio. Las
herramientas gestionan **eventos académicos y reservaciones de salones** sobre
una base SQLite local.

```
usuario -> cliente/chat -> LLM local (Ollama) -> llamada MCP -> herramienta
        -> LLM local -> respuesta al usuario
```

## Herramientas MCP

| Herramienta | Qué hace |
|---|---|
| `consultar_salones` | Lista los salones, su capacidad y equipamiento |
| `consultar_disponibilidad` | Salones libres para un horario y número de asistentes |
| `registrar_evento` | Crea un evento (queda `pendiente`) |
| `reservar_salon` | Reserva un salón para un evento y lo marca `confirmado` |
| `consultar_eventos` | Lista eventos con su reservación activa |
| `consultar_reservaciones` | Reservaciones activas que aún no han comenzado |
| `modificar_evento` | Edita nombre, descripción, responsable o asistentes |
| `cancelar_evento` | Cancela el evento y su reservación activa |

Validaciones (devuelven un error comprensible al LLM): campos obligatorios,
enteros positivos, fechas ISO 8601 con zona horaria, fecha de inicio no
pasada, fin posterior al inicio, evento/salón existentes, salón activo,
capacidad suficiente y empalme de horarios (con transacción `BEGIN IMMEDIATE`).

## Requisitos

- Python 3.11 o superior
- [Ollama](https://ollama.com) instalado y en ejecución
- (Opcional) Node.js, solo para el frontend Vue

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Crear la base de datos con los datos de prueba (salones y eventos):

```bash
python -m baseDatos.datos_iniciales
```

Descargar el modelo local:

```bash
ollama pull qwen3:4b
```

## Configuración

La dirección del servidor MCP, la URL de Ollama y el modelo **no están fijos en
el código**. Se leen en [configuracion.py](configuracion.py) en este orden
(el último gana): valores por defecto, archivo `config.json`, variables de
entorno.

```bash
cp config.example.json config.json   # y edita lo que necesites
```

```json
{
  "mcp": { "scheme": "http", "host": "127.0.0.1", "port": 8000, "path": "/mcp" },
  "llm": { "provider": "ollama", "baseUrl": "http://localhost:11434", "model": "qwen3:4b" }
}
```

También puedes usar variables de entorno (ver [.env.example](.env.example)):
`MCP_SCHEME`, `MCP_HOST`, `MCP_PORT`, `MCP_PATH`, `LLM_BASE_URL`, `LLM_MODEL`.
Para usar otro archivo de configuración: `ASISTENTE_CONFIG=ruta/config.json`.

Ejemplo, cambiar puerto y modelo sin editar nada:

```bash
MCP_PORT=9000 LLM_MODEL=qwen2.5:7b python -m servidor.principal
```

El servidor y el cliente deben usar la misma configuración.

## Ejecución

1. Iniciar Ollama (si no está corriendo): `ollama serve`
2. Iniciar el servidor MCP (terminal 1):

   ```bash
   python -m servidor.principal
   ```

   Imprime `Servidor MCP escuchando en http://127.0.0.1:8000/mcp`.

3. Iniciar el chat (terminal 2):

   ```bash
   python -m cliente.principal
   ```

   Al arrancar muestra la configuración efectiva (modelo, URL del LLM y URL del
   MCP) y las herramientas descubiertas con `list_tools`. Para cada consulta
   muestra qué herramienta pidió el LLM, sus argumentos y el resultado MCP antes
   de la respuesta final. Escribe `salir` para terminar; el historial se
   conserva durante toda la sesión, y para empezar una conversación nueva basta
   con reiniciar el cliente.

### Ejemplo de salida

```
Configuración efectiva
Modelo local: qwen3:4b
API del LLM: http://localhost:11434/api/chat
Servidor MCP: http://127.0.0.1:8000/mcp

Herramientas MCP descubiertas:
- consultar_salones: Consulta los salones registrados en el sistema
...
Tú: ¿Qué salones tienen capacidad para 35 personas?

[LLM] Enviando conversación y herramientas al modelo...
[LLM] El modelo solicita la herramienta: consultar_salones

--- LLAMADA MCP ---
Herramienta: consultar_salones
Argumentos: {}
Estado: correcto
Resultado MCP: [...]
-------------------

[LLM] Enviando el resultado de la herramienta al modelo...
Asistente: ...
```

## Flujo implementado

Todo está en [cliente/conversacion.py](cliente/conversacion.py):

1. Se conecta al servidor MCP y descubre las herramientas (`list_tools`).
2. Envía al LLM la conversación y las herramientas (formato Ollama `/api/chat`).
3. El LLM responde con `tool_calls` (decide él qué herramienta y con qué
   argumentos; no hay reglas `if/else` por pregunta).
4. El cliente invoca la herramienta real con `call_tool` y muestra nombre,
   argumentos y resultado.
5. Agrega el resultado al historial como mensaje `role: "tool"`.
6. Vuelve a consultar al LLM; el ciclo se repite hasta que responde sin
   `tool_calls`.

Si una herramienta falla (por ejemplo, una validación), el cliente se lo pasa al
LLM como error para que se lo explique al usuario sin inventar éxito.

## Pruebas

Las pruebas de herramientas y validaciones usan una base temporal. La prueba
`prueba_cliente_mcp.py` necesita el servidor MCP corriendo.

```bash
pytest
```

## Frontend web (opcional)

Además de la consola hay una interfaz Vue que consume una API FastAPI
([servidor/api.py](servidor/api.py)) que reutiliza el mismo cliente:

```bash
uvicorn servidor.api:app --reload --port 8001   # con el servidor MCP activo
cd frontend-asistente && npm install && npm run dev
```

## Evidencias

Las capturas o transcripciones solicitadas (servidor iniciado, configuración
mostrada, herramientas descubiertas, conversación con llamada MCP y un caso de
validación) están en la carpeta `evidencias/`.

## Estructura

```
configuracion.py        Configuración (archivo JSON + variables de entorno)
config.example.json     Plantilla de configuración
.env.example            Plantilla de variables de entorno
servidor/               Servidor MCP (herramientas, validaciones) y API web
cliente/                Cliente MCP, cliente Ollama y chat de consola
baseDatos/              Estructura SQL, conexión y datos iniciales
pruebas/                Pruebas con pytest
frontend-asistente/     Interfaz Vue (opcional)
```

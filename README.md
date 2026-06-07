# Python Financial Agent

Agente inteligente de finanzas personales construido con **LangChain**, **FastAPI** y **Supabase**. Analiza transacciones de Apple Wallet y correos de Outlook, detecta anomalías, envía alertas por Telegram y registra gastos en Google Drive — usando exclusivamente modelos de lenguaje gratuitos.

---

## Tabla de contenidos

- [Arquitectura](#arquitectura)
- [Diagrama de flujo de componentes](#diagrama-de-flujo-de-componentes)
- [Comparativa n8n vs LangChain](#comparativa-n8n-vs-langchain)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Uso](#uso)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Modelos utilizados](#modelos-utilizados)
- [Declaración de uso de inteligencia artificial](#declaración-de-uso-de-inteligencia-artificial)

---

## Arquitectura

El sistema expone dos webhooks HTTP que reciben transacciones en tiempo real. Cada transacción es procesada por un agente LangChain que invoca herramientas especializadas, genera un análisis estructurado y dispara los servicios de salida.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        ENTRADAS (Triggers)                          │
│                                                                     │
│   Apple Wallet ──► POST /webhook/apple-wallet                       │
│   Outlook      ──► POST /webhook/outlook                            │
│   Usuario      ──► POST /chat                                       │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         FastAPI + Pydantic                          │
│                                                                     │
│   AppleWalletPayload  ──►  validación  ──►  limpiar_strings()       │
│   OutlookEmailPayload ──►  validación  ──►  serialización JSON      │
│   ChatRequest         ──►  validación  ──►  session_id              │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Agente LangChain                               │
│                                                                     │
│   Modelo principal : GLM-4.5-air (OpenRouter — gratuito)            │
│   Modelo fallback  : Llama-3.3-70B (Groq — gratuito)                │
│                                                                     │
│   ┌──────────── agent_scratchpad (razonamiento interno) ──────────┐ │
│   │  1. Decide qué tool invocar                                   │ │
│   │  2. Recibe el resultado                                       │ │
│   │  3. Repite hasta tener suficiente información                 │ │
│   │  4. Genera respuesta final en JSON                            │ │
│   └───────────────────────────────────────────────────────────────┘ │
└──────┬──────────────┬──────────────┬──────────────┬─────────────────┘
       │              │              │              │
       ▼              ▼              ▼              ▼
┌────────────┐ ┌────────────┐ ┌──────────┐ ┌────────────────┐
│  Tool 1    │ │  Tool 2    │ │  Tool 3  │ │    Tool 4      │
│            │ │            │ │          │ │                │
│ historial  │ │   tasa_    │ │ buscar_  │ │    buscar_     │
│  _gastos   │ │  cambio    │ │wikipedia │ │ comercio_      │
│            │ │            │ │          │ │   google       │
│ Supabase   │ │ open.er-   │ │Wikipedia │ │  SerpAPI       │
│ VectorDB   │ │  api.com   │ │   API    │ │                │
│            │ │            │ │          │ │                │
│ Embeddings │ │ Gratuito   │ │ Gratuito │ │ Requiere key   │
│ HuggingFace│ │ sin key    │ │ sin key  │ │                │
└─────┬──────┘ └────────────┘ └──────────┘ └────────────────┘
      │
      ▼
┌─────────────────────────┐
│   Supabase Vector DB    │
│                         │
│  tabla: documents       │
│  función: match_        │
│           documents()   │
│                         │
│  Embeddings:            │
│  distilbert-base-nli    │
│  (HuggingFace — free)   │
└─────────────────────────┘

       │ (respuesta JSON del agente)
       ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    procesar_respuesta()                             │
│                                                                     │
│   regex ──► extrae JSON ──► GastoAnalysis (Pydantic) ──► validación │
└──────────────────────────────┬──────────────────────────────────────┘
                               │  es_gasto_valido == True
                               ▼
              ┌────────────────┴────────────────┐
              ▼                                 ▼
   ┌─────────────────────┐           ┌─────────────────────┐
   │  Telegram Bot API   │           │   Google Drive API  │
   │                     │           │                     │
   │  alerta_mensaje     │           │  Descargar CSV  ──► │
   │  parse_mode=HTML    │           │  Agregar fila   ──► │
   │                     │           │  Subir CSV      ──► │
   └─────────────────────┘           │  (en memoria,       │
                                     │   sin disco)        │
                                     └─────────────────────┘
```

---

## Diagrama de flujo de componentes

```
config.py (Settings)
    │
    ├──► agents/financial_agent.py
    │         │
    │         ├── LLM: GLM-4.5-air ──► fallback: Llama-3.3-70B
    │         ├── tools/ ──► [historial, tasa_cambio, wikipedia, google]
    │         └── AgentExecutor ──► agent_executor
    │
    ├──► agents/chat_agent.py
    │         │
    │         ├── LLM: GLM-4.5-air ──► fallback: Llama-3.3-70B
    │         ├── tools/ ──► [historial, tasa_cambio]
    │         ├── RunnableWithMessageHistory ──► memoria por session_id
    │         └── AgentExecutor ──► chat_executor
    │
    ├──► tools/
    │         ├── transactions_history.py ──► Supabase VectorStore
    │         ├── exchange_rate.py        ──► open.er-api.com
    │         └── search.py               ──► Wikipedia / SerpAPI
    │
    ├──► services/
    │         ├── telegram.py ──► Bot API (requests)
    │         └── drive.py    ──► Google Drive API (service_account)
    │
    ├──► schemas.py
    │         ├── AppleWalletPayload
    │         ├── OutlookEmailPayload
    │         ├── GastoAnalysis
    │         └── ChatRequest
    │
    └──► main.py (FastAPI)
              ├── POST /webhook/apple-wallet ──► agent_executor
              ├── POST /webhook/outlook      ──► agent_executor
              ├── POST /chat                 ──► chat_executor
              └── GET  /health
```

---

## Comparativa n8n vs LangChain

| Criterio | Sub-criterio | n8n | LangChain |
|---|---|---|---|
| **Forma de trabajar** | Cómo se construye | Visual y amigable — arrastras nodos y los conectas sin escribir código. Ideal si no eres programador. | Requiere escribir código Python. Más trabajo al inicio pero mayor control a largo plazo. |
| **Configuración** | Trabajo tras bambalinas | Automática — los nodos vienen listos con autenticación y serialización incluidas. | Manual — el desarrollador configura cada capa: memoria, prompts, parsers y herramientas. |
| **Conectar apps** | Integraciones disponibles | +400 conectores nativos con OAuth gestionado. Conectar Google, Telegram u Outlook toma minutos. | A mano — cada integración requiere código propio vía HTTP o SDKs de terceros. |
| **Control de la IA** | Intervención en el razonamiento | El agente es una caja negra. No se puede modificar su proceso a mitad de ejecución. | Control total — interceptar tool calls, modificar resultados intermedios y cancelar ejecuciones. |
| **Nuevas funciones** | Crear herramientas propias | Limitado a los nodos disponibles en la plataforma o a JavaScript genérico. | Cualquier función Python se convierte en tool con `@tool`. Sin límites de funcionalidad. |
| **Pruebas de errores** | Calidad antes de producción | No hay forma de hacer tests unitarios. Validar requiere ejecutar el flujo completo con datos reales. |  Cada tool se testea de forma aislada con pytest. El LLM se puede mockear en CI/CD. |
| **Gran volumen** | Soportar miles de usuarios | Limitado por el plan Cloud o los recursos del servidor self-hosted. | Escala horizontalmente con múltiples workers de Uvicorn, Docker o Kubernetes. |
| **Costo operativo** | Cuánto pagas por mes | Gratuito con limitaciones o desde $20 USD/mes en Cloud, subiendo con el volumen. | Gratuito — la herramienta no tiene costo. Solo se paga el servidor donde se despliega. |

---

## Requisitos

- Python 3.11+
- Cuenta en [Supabase](https://supabase.com) (plan gratuito)
- Cuenta en [OpenRouter](https://openrouter.ai) (gratuito)
- Cuenta en [Groq](https://console.groq.com) (gratuito)
- Cuenta en [HuggingFace](https://huggingface.co) (gratuito)
- Bot de Telegram ([@BotFather](https://t.me/BotFather))
- Google Cloud Project con Drive API habilitada + `service_account.json`
- SerpAPI key (opcional — fallback de búsqueda)

---

## Instalación

```bash
# Clonar el repositorio
git clone https://github.com/tu-usuario/python-financial-agent
cd python-financial-agent

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
```

---

## Configuración

Crea un archivo `.env` en la raíz del proyecto:

```env
OPENROUTER_API_KEY=sk-or-...
GROQ_API_KEY=gsk_...
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=eyJ...
GOOGLE_DRIVE_FILE_ID=1eek...
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789
SERPAPI_API_KEY=...
HUGGINGFACE_API_KEY=hf_...
EXCHANGE_RATE_API_KEY=...
```

Coloca el archivo `service_account.json` de Google Cloud en la raíz del proyecto y comparte el CSV de gastos con el email de la cuenta de servicio (`client_email` dentro del JSON).

### Configuración de Supabase

Ejecuta esta función SQL en el editor de Supabase para habilitar la búsqueda vectorial:

```sql
create or replace function match_documents (
  query_embedding vector(384),
  match_count int default 3,
  filter jsonb default '{}'
)
returns table (id bigint, content text, metadata jsonb, similarity float)
language plpgsql as $$
begin
  return query
  select documents.id, documents.content, documents.metadata,
         1 - (documents.embedding <=> query_embedding) as similarity
  from documents
  order by documents.embedding <=> query_embedding
  limit match_count;
end;
$$;
```

---

## Uso

```bash
# Iniciar el servidor
uvicorn main:app --reload

# Documentación interactiva disponible en:
# http://localhost:8000/docs
```

### Endpoints disponibles

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `POST` | `/webhook/apple-wallet` | Procesa una transacción de Apple Wallet |
| `POST` | `/webhook/outlook` | Procesa un correo de extracto bancario |
| `POST` | `/chat` | Chat conversacional con memoria por sesión |
| `GET` | `/health` | Verificación de estado del servicio |

### Ejemplo — Apple Wallet

```bash
curl -X POST http://localhost:8000/webhook/apple-wallet \
  -H "Content-Type: application/json" \
  -d '{
    "tarjeta": "Nu Mastercard Debit",
    "comercio": "Estacion De Servicio Central",
    "cantidad": "$ 37.880",
    "nombre": "Estacion De Servicio Central",
    "transaccion": "TXN-20260603-001",
    "moneda": "COP"
  }'
```

### Ejemplo — Chat conversacional

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "usuario_1", "mensaje": "cuanto gaste en gasolina este mes?"}'
```

---

## Estructura del proyecto

```
python-financial-agent/
├── agents/
│   ├── financial_agent.py       # Agente principal de análisis de transacciones
│   └── chat_agent.py            # Agente conversacional con memoria por sesión
├── services/
│   ├── telegram.py              # Envío de alertas por Telegram
│   └── drive.py                 # Lectura y escritura del CSV en Google Drive
├── tools/
│   ├── transactions_history.py  # RAG con Supabase + HuggingFace embeddings
│   ├── exchange_rate.py         # Conversión de monedas (open.er-api.com)
│   └── search.py                # Búsqueda en Wikipedia y Google
├── utils/
│   └── logger.py                # Logger estructurado con rotación diaria
├── colab/
│   └── financial_agent_Luis_Henao.ipynb  # Demo interactiva del proyecto
├── workflow/
│   └── Proyecto SI1 - Luis Henao.json    # Flujo n8n exportado
├── main.py                      # FastAPI — endpoints y orquestación
├── schemas.py                   # Modelos Pydantic de entrada y salida
├── config.py                    # Variables de entorno con pydantic-settings
├── service_account.json         # Credenciales Google Cloud (no incluir en git)
├── .env                         # Variables de entorno (no incluir en git)
├── .gitignore
└── requirements.txt
```

---

## Modelos utilizados

| Modelo | Proveedor | Rol | Costo |
|--------|-----------|-----|-------|
| `z-ai/glm-4.5-air` | OpenRouter | LLM principal del agente | Gratuito |
| `llama-3.3-70b-versatile` | Groq | LLM de fallback | Gratuito |
| `distilbert-base-nli-mean-tokens` | HuggingFace | Embeddings para RAG | Gratuito |

---

## Declaración de uso de inteligencia artificial

Este proyecto fue desarrollado con asistencia de herramientas de IA generativa como apoyo durante el proceso de desarrollo académico.

### Herramientas utilizadas

| Herramienta | Proveedor | Área de uso |
|-------------|-----------|-------------|
| **Claude** | Anthropic — claude.ai | Desarrollo del agente en Python, arquitectura, depuración y documentación |
| **Gemini** | Google | Automatización de Apple Shortcuts en iPhone y vectorización del CSV en n8n |

### Usos específicos

| Área | Herramienta | Uso dado | Validación del autor |
|------|-------------|----------|----------------------|
| Arquitectura del proyecto | Claude | Definición de la estructura de carpetas y separación de responsabilidades | Revisada y ajustada según criterio propio |
| LangChain | Claude | Implementación inicial de `AgentExecutor`, `RunnableWithMessageHistory` y `@tool` | Probada en ejecución real, depurada y corregida iterativamente |
| Supabase RAG | Claude | Configuración del `SupabaseVectorStore` y función SQL `match_documents` | Ejecutada en Supabase y validada con datos reales del historial |
| Algoritmo Genético | Claude | Diseño del cromosoma, función de fitness, operadores genéticos y loop principal | Analizado línea por línea, parámetros ajustados con base en resultados reales |
| Depuración | Claude | Diagnóstico de errores como `Invalid Record Length`, bug de `sessionKey` y parseo de JSON | Cada corrección aplicada, probada y confirmada por el autor |
| Documentación | Claude | Estructura del README, guión del video y análisis crítico del AG | Revisado y adaptado al contexto real del proyecto |
| Apple Shortcuts (iPhone) | Gemini | Automatización de la shortcut que captura transacciones NFC y las envía al webhook | Lógica revisada, campos mapeados y probada con transacciones reales |
| Vectorización CSV en n8n | Gemini | Configuración del pipeline mensual de actualización del RAG en Supabase | Validada con ejecución del flujo y verificación de registros en Supabase |

### Declaración de autoría

El diseño del sistema, las decisiones de arquitectura, la integración con servicios externos (Supabase, Google Drive, Telegram, OpenRouter, Groq), las pruebas en producción y el análisis de resultados fueron realizados por **Luis Miguel Henao García**. Las herramientas de IA fueron utilizadas como asistentes de desarrollo, no como sustitutos del trabajo intelectual.

**Autor:** Luis Miguel Henao García  
**Materia:** Sistemas Inteligentes I — Universidad de Caldas  
**Fecha:** Junio 2026
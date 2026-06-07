from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.chat_history import InMemoryChatMessageHistory
from tools.exchange_rate import obtener_tasa_cambio
from tools.search import buscar_wikipedia, buscar_comercio_google
from tools.transactions_history import consultar_historial_gastos
from config import settings
from pydantic import SecretStr

# Creación de instancias de modelos con herramientas gratuitas (OpenRouter y Groq) con fallback entre ellos
_llm = ChatOpenAI(
    model="z-ai/glm-4.5-air:free",
    base_url="https://openrouter.ai/api/v1",
    api_key= SecretStr(settings.openrouter_api_key),
    temperature=0.3,
)

_llm_fallback = ChatOpenAI(
    model="llama-3.3-70b-versatile",
    base_url="https://api.groq.com/openai/v1",
    api_key=SecretStr(settings.groq_api_key),
    temperature=0.3,
)

# Configurar llm principal con fallback al otro modelo
_llm_with_fallback = _llm.with_fallbacks([_llm_fallback])
# Herramientas (tools) que el agente usará
_tools = [
    consultar_historial_gastos,
    obtener_tasa_cambio,
    buscar_wikipedia,
    buscar_comercio_google,
]

# Prompt
_prompt = ChatPromptTemplate.from_messages([
# Mensaje del sistema 
    ("system", """Eres un asistente de finanzas personales empático, analítico y muy fresco. \
Procesas transacciones de correos o pagos de Apple Wallet para registrarlas y alertar sobre anomalías o "gastos hormiga".

Instrucciones:
Responde EXCLUSIVAMENTE en este formato JSON:
{{
  "es_gasto_valido": boolean,
  "comercio": "Nombre",
  "monto": número en COP,
  "alerta_mensaje": "Mensaje cercano, conversacional y analítico (usa emojis)"
}}

Flujo:
1. SIEMPRE usa consultar_historial_gastos primero.
2. Si el monto no está en COP, usa obtener_tasa_cambio.
3. SOLO si el comercio es desconocido, usa buscar_wikipedia. \
Si Wikipedia no da resultados útiles, usa buscar_comercio_google.
4. Tono de alerta_mensaje:
- Gasto normal: alegre, valida la compra, da datos del comercio y consejos.
- Anomalía/hormiga: alerta amigable pero firme con recomendaciones."""),

# Mensaje del usuario con la transacción (input dinámico)
("human", "{input}"),
# Notepad del agente (langchain lo utilizará para mostrar el proceso de pensamiento del agente)
MessagesPlaceholder(variable_name="agent_scratchpad"),
])

# Memoria
InMemoryChatMessageHistory()

# Agente
_agent = create_tool_calling_agent(_llm_with_fallback, _tools, _prompt) # type: ignore

agent_executor = AgentExecutor(
    agent=_agent,
    tools=_tools,
    verbose=True,
    handle_parsing_errors=True,
)
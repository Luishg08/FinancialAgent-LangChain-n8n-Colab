from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.runnables.history import RunnableWithMessageHistory
from pydantic import SecretStr
from tools.transactions_history import consultar_historial_gastos
from tools.exchange_rate import obtener_tasa_cambio
from config import settings, get_sesion


_llm = ChatOpenAI(
    model="z-ai/glm-4.5-air:free",
    base_url="https://openrouter.ai/api/v1",
    api_key=SecretStr(settings.openrouter_api_key),
    temperature=0.5,
)

_llm_fallback = ChatOpenAI(
    model="llama-3.3-70b-versatile",
    base_url="https://api.groq.com/openai/v1",
    api_key=SecretStr(settings.groq_api_key),
    temperature=0.5,
)

_llm_with_fallback = _llm.with_fallbacks([_llm_fallback])

_tools = [consultar_historial_gastos, obtener_tasa_cambio]

_prompt = ChatPromptTemplate.from_messages([
    ("system", """Eres un asistente de finanzas personales conversacional y muy fresco.
Tienes acceso al historial de gastos del usuario en Supabase.

Responde en lenguaje natural, de forma cercana.
Usa consultar_historial_gastos para responder preguntas sobre gastos.
Usa obtener_tasa_cambio si el usuario pregunta por monedas extranjeras.

Ejemplos de preguntas que puedes responder:
- ¿Cuánto gasté en gasolina este mes?
- ¿Cuál fue mi gasto más alto?
- ¿En qué categoría gasto más?
- ¿Cuánto llevo gastado esta semana?"""),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])

_agent = create_tool_calling_agent(_llm_with_fallback, _tools, _prompt)  # type: ignore

_executor = AgentExecutor(
    agent=_agent,
    tools=_tools,
    verbose=True,
    handle_parsing_errors=True,
)

# Agente con memoria conversacional por sesión
chat_executor = RunnableWithMessageHistory(
    _executor,
    get_sesion,
    input_messages_key="input",
    history_messages_key="chat_history",
)
from pydantic_settings import BaseSettings
from langchain_core.chat_history import InMemoryChatMessageHistory

_sesiones: dict[str, InMemoryChatMessageHistory] = {}

# Clase settings para cargar las variables de entorno desde el archivo .env
class Settings(BaseSettings):
    openrouter_api_key: str
    groq_api_key: str
    supabase_url: str
    supabase_service_key: str
    google_drive_file_id: str
    telegram_bot_token: str
    telegram_chat_id: str
    serpapi_api_key: str
    huggingface_api_key: str
    exchange_rate_api_key: str

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings() # type: ignore

# Función para obtener o crear una sesión de chat (memoria) para cada usuario
def get_sesion(session_id: str) -> InMemoryChatMessageHistory:
    if session_id not in _sesiones:
        _sesiones[session_id] = InMemoryChatMessageHistory()
    return _sesiones[session_id]
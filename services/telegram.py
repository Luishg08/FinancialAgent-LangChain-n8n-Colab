import requests
from config import settings

def enviar_alerta(mensaje: str) -> bool:
    """
    Envía un mensaje de texto al chat de Telegram configurado.
    Retorna True si fue exitoso, False si falló.
    """
    try:
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"

        payload = {
            "chat_id": settings.telegram_chat_id,
            "text": mensaje,
            "parse_mode": "HTML",
        }

        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return True

    except requests.RequestException as e:
        print(f"Error enviando mensaje Telegram: {str(e)}")
        return False
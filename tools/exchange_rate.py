import requests
from langchain.tools import tool
from config import settings

@tool
def obtener_tasa_cambio(moneda: str) -> str:
    """
    Convierte una moneda extranjera a COP.
    Útil cuando el monto de una transacción no está en pesos colombianos.
    Parámetro: código de moneda origen, ej: 'USD', 'EUR'.
    """
    try:
        if moneda.upper() == "COP":
            return "El monto ya está en COP, no se necesita conversión."

        # Usar la API de ExchangeRate-API para obtener el valor del dólar (solo en COP)
        url = f"https://v6.exchangerate-api.com/v6/{settings.exchange_rate_api_key}/pair/{moneda.upper()}/COP"
        response = requests.get(url, timeout=5)
        response.raise_for_status()

        data = response.json()
        
        # Obtener solo el valor numérico de la tasa de cambio
        tasa = data["conversion_rate"] 

        return f"1 {moneda.upper()} = {tasa:,.2f} COP"

    except requests.RequestException as e:
        return f"Error consultando tasa de cambio: {str(e)}"
from langchain.tools import tool
from langchain_community.utilities import SerpAPIWrapper, WikipediaAPIWrapper
from config import settings

# Inicializar herramientas de búsqueda con claves API desde config.py
_serp = SerpAPIWrapper(serpapi_api_key=settings.serpapi_api_key)
_wiki = WikipediaAPIWrapper(lang="es", top_k_results=1, doc_content_chars_max=500, wiki_client=None)


@tool
def buscar_comercio_google(consulta: str) -> str:
    """
    Busca en Google información de un comercio o entidad
    financiera desconocida que aparezca en una transacción bancaria.
    SOLO usar si el comercio no es una app o tienda ampliamente conocida en Colombia
    (Rappi, Netflix, Uber, Éxito, PriceSmart, etc.).
    SOLO usar si buscar_wikipedia no devolvió resultados útiles.
    """
    try:
        return _serp.run(consulta)
    except Exception as e:
        return f"Error en búsqueda Google: {str(e)}"


@tool
def buscar_wikipedia(consulta: str) -> str:
    """
    Busca en Wikipedia el significado o contexto de un comercio o entidad
    desconocida en una transacción.
    """
    try:
        return _wiki.run(consulta)
    except Exception as e:
        return f"Error en búsqueda Wikipedia: {str(e)}"
from langchain.tools import tool
from langchain_community.vectorstores import SupabaseVectorStore
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from supabase import create_client
from config import settings

# Inicializar embeddings (modelo de HuggingFace para generar vectores de las transacciones) 
_embeddings = HuggingFaceEndpointEmbeddings(
    huggingfacehub_api_token=settings.huggingface_api_key,
    model="sentence-transformers/distilbert-base-nli-mean-tokens"
)


# Inicializar cliente de Supabase y vectorstore para consultas al historial de gastos
_supabase = create_client(settings.supabase_url, settings.supabase_service_key)
_vectorstore = SupabaseVectorStore(
    client=_supabase,
    embedding=_embeddings,
    table_name="documents", # Nombre de la tabla donde se almacenan los gastos vectorizados
    query_name="match_documents",
    chunk_size=3,
)

@tool
def consultar_historial_gastos(consulta: str) -> str:
    """
    Consulta el historial de gastos del usuario en Supabase.
    Útil para comparar montos, detectar patrones de consumo,
    calcular promedios por categoría o comercio.
    SIEMPRE usar esta herramienta primero antes que cualquier otra.
    """
    try:
        # Realizar búsqueda en similitud con un límite de 3 resultados para no saturar la respuesta
        docs = _vectorstore.similarity_search(consulta, k=3, filter={})

        if not docs:
            return "No se encontraron gastos similares en el historial."

        resultados = []
        for doc in docs:
            resultados.append(doc.page_content)

        # Unir los resultados en una sola cadena de texto para devolver al agente
        return "\n---\n".join(resultados)

    except Exception as e:
        return f"Error consultando historial: {str(e)}"
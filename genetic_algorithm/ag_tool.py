"""
Expone el Algoritmo Genético como tool de LangChain.

Uso:
    from genetic_algorithm.ag_tool import construir_tool_ag

    tool = construir_tool_ag(mejor_cromosoma)
    tools = [tool, consultar_historial_gastos, ...]
"""

from langchain.tools import tool
from genetic_algorithm.ag_categorizer import categorizar, tokenizar


def construir_tool_ag(mejor_cromosoma: list[tuple[str, str]]):
    """
    Construye y retorna la tool de LangChain con el cromosoma entrenado.
    Debe llamarse después de ejecutar_ag().
    """

    @tool
    def categorizar_gasto_ag(nota: str) -> str:
        """
        Usa un Algoritmo Genético entrenado con el historial real de gastos
        para sugerir la categoria de una transaccion nueva.
        Llama a esta tool SIEMPRE antes de asignar una categoria al gasto.
        Retorna la categoria sugerida y la confianza del modelo.
        Parametro: texto de la nota o descripcion de la transaccion.
        """
        categoria = categorizar(nota, mejor_cromosoma)

        tokens_nota = tokenizar(nota)
        reglas_activas = [
            palabra for palabra, cat in mejor_cromosoma
            if palabra in tokens_nota and cat == categoria
        ]
        total_reglas_categoria = [
            palabra for palabra, cat in mejor_cromosoma
            if cat == categoria
        ]
        confianza = (
            len(reglas_activas) / len(total_reglas_categoria)
            if total_reglas_categoria else 0.0
        )

        return (
            f"Categoria sugerida: {categoria}\n"
            f"Confianza: {confianza:.0%}\n"
            f"Reglas activadas: {', '.join(reglas_activas) if reglas_activas else 'ninguna (categoria por defecto)'}"
        )

    return categorizar_gasto_ag
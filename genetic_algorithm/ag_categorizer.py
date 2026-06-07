import re
import time
import random
from collections import Counter


# ── Parámetros del AG ──────────────────────────────────────────────────────
NUM_REGLAS   = 20    # Reglas por cromosoma
POP_SIZE     = 60    # Individuos en la población
GENERACIONES = 40    # Iteraciones del AG
P_CRUCE      = 0.8   # Probabilidad de cruce
P_MUTACION   = 0.15  # Probabilidad de mutación por regla
CAT_DEFAULT  = "Gastos personales 💸"


def tokenizar(texto: str) -> list[str]:
    """Extrae palabras de más de 3 letras de un texto."""
    return [t for t in re.findall(r"[a-záéíóúñü]+", texto.lower()) if len(t) > 3]


def construir_vocabulario(gastos_df, top_n: int = 60) -> list[str]:
    """
    Construye el vocabulario de palabras clave a partir del DataFrame de gastos.
    Retorna las top_n palabras más frecuentes en la columna 'Nota'.
    """
    todas = []
    for nota in gastos_df["Nota"].dropna():
        todas.extend(tokenizar(nota))
    return [p for p, _ in Counter(todas).most_common(top_n)]


def obtener_categorias(gastos_df) -> list[str]:
    """Retorna la lista de categorías únicas del DataFrame."""
    return sorted(gastos_df["Categoría"].dropna().unique().tolist())


# ── Representación del cromosoma ───────────────────────────────────────────

def cromosoma_aleatorio(vocabulario: list[str], categorias: list[str]) -> list[tuple[str, str]]:
    """Genera un cromosoma con NUM_REGLAS reglas aleatorias (palabra, categoría)."""
    return [
        (random.choice(vocabulario), random.choice(categorias))
        for _ in range(NUM_REGLAS)
    ]


def categorizar(nota: str, cromosoma: list[tuple[str, str]]) -> str:
    """
    Aplica el cromosoma a una nota.
    Retorna la categoría de la primera regla que haga match, o CAT_DEFAULT.
    """
    tokens = tokenizar(nota)
    for palabra, categoria in cromosoma:
        if palabra in tokens:
            return categoria
    return CAT_DEFAULT


# ── Función de fitness ─────────────────────────────────────────────────────

def fitness(cromosoma: list[tuple[str, str]], gastos_df) -> float:
    """
    Porcentaje de registros del DataFrame correctamente categorizados.
    Rango: 0.0 → 1.0
    """
    correctos = sum(
        1 for _, row in gastos_df.iterrows()
        if categorizar(row["Nota"], cromosoma) == row["Categoría"]
    )
    return correctos / len(gastos_df)


# ── Operadores genéticos ───────────────────────────────────────────────────

def seleccion_torneo(
    poblacion: list, fitnesses: list[float], k: int = 3
) -> list[tuple[str, str]]:
    """Selecciona el mejor individuo de k candidatos aleatorios."""
    candidatos = random.sample(range(len(poblacion)), k)
    mejor = max(candidatos, key=lambda i: fitnesses[i])
    return poblacion[mejor]


def cruce(
    padre_a: list[tuple[str, str]],
    padre_b: list[tuple[str, str]]
) -> tuple[list, list]:
    """Cruce en un punto. Retorna dos hijos."""
    if random.random() > P_CRUCE:
        return padre_a[:], padre_b[:]
    punto = random.randint(1, NUM_REGLAS - 1)
    return padre_a[:punto] + padre_b[punto:], padre_b[:punto] + padre_a[punto:]


def mutar(
    cromosoma: list[tuple[str, str]],
    vocabulario: list[str],
    categorias: list[str]
) -> list[tuple[str, str]]:
    """Muta cada regla con probabilidad P_MUTACION."""
    return [
        (random.choice(vocabulario), random.choice(categorias))
        if random.random() < P_MUTACION
        else regla
        for regla in cromosoma
    ]


# ── Loop principal ─────────────────────────────────────────────────────────

def ejecutar_ag(
    gastos_df,
    verbose: bool = True
) -> tuple[list, list[float], list[float], float]:
    """
    Ejecuta el AG completo sobre el DataFrame de gastos.

    Retorna:
        mejor_cromosoma   : lista de reglas (palabra, categoría)
        historial_mejor   : fitness del mejor individuo por generación
        historial_promedio: fitness promedio por generación
        duracion          : tiempo total de ejecución en segundos
    """
    vocabulario = construir_vocabulario(gastos_df)
    categorias  = obtener_categorias(gastos_df)

    poblacion = [cromosoma_aleatorio(vocabulario, categorias) for _ in range(POP_SIZE)]
    historial_mejor    = []
    historial_promedio = []

    if verbose:
        print(f"Iniciando AG | Poblacion: {POP_SIZE} | Generaciones: {GENERACIONES} | Reglas: {NUM_REGLAS}")
        print(f"{'Gen':>4}  {'Mejor':>8}  {'Promedio':>8}")
        print("─" * 28)

    inicio = time.time()

    for gen in range(GENERACIONES):
        fitnesses = [fitness(c, gastos_df) for c in poblacion]

        mejor_idx    = max(range(len(fitnesses)), key=lambda i: fitnesses[i])
        mejor_fit    = fitnesses[mejor_idx]
        promedio_fit = sum(fitnesses) / len(fitnesses)
        elite        = poblacion[mejor_idx][:]

        historial_mejor.append(mejor_fit)
        historial_promedio.append(promedio_fit)

        if verbose and (gen % 5 == 0 or gen == GENERACIONES - 1):
            print(f"{gen+1:>4}  {mejor_fit:>8.2%}  {promedio_fit:>8.2%}")

        nueva_poblacion = [elite]
        while len(nueva_poblacion) < POP_SIZE:
            pa = seleccion_torneo(poblacion, fitnesses)
            pb = seleccion_torneo(poblacion, fitnesses)
            ha, hb = cruce(pa, pb)
            nueva_poblacion.append(mutar(ha, vocabulario, categorias))
            if len(nueva_poblacion) < POP_SIZE:
                nueva_poblacion.append(mutar(hb, vocabulario, categorias))

        poblacion = nueva_poblacion

    duracion = time.time() - inicio
    mejor_final = max(poblacion, key=lambda c: fitness(c, gastos_df))

    if verbose:
        print("─" * 28)
        print(f"Fitness final  : {fitness(mejor_final, gastos_df):.2%}")
        print(f"Tiempo total   : {duracion:.1f}s")

    return mejor_final, historial_mejor, historial_promedio, duracion
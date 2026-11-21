"""Ejercicio de Machine Learning: clasificar un texto de bienestar en una de las 4 categorías de HYDISA.

Compara dos formas de hacerlo con el MISMO conjunto de prueba:
  1. El motor de reglas actual de HYDISA (palabras clave exactas, `MotorReglas`).
  2. Un modelo entrenado: TF-IDF de caracteres + regresión logística (scikit-learn).

Importante (regla RN-15 de HYDISA): este ejercicio NO emite diagnósticos ni recomendaciones médicas y NO
reemplaza al motor de reglas; solo asigna una categoría de bienestar a un texto, de forma aislada del producto.

Ejecutar desde la carpeta del proyecto:   py -m ejercicios_emergentes.ml.clasificador
"""
import csv
import sys
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import make_pipeline

from hydisa.motor_reglas import MotorReglas

from .datos_entrenamiento import generar

CATEGORIAS = ["Físico", "Emocional", "Mental", "Energético"]
RUTA_PRUEBA = Path(__file__).with_name("datos_prueba.csv")


def entrenar():
    """Entrena el modelo con los datos sintéticos y lo devuelve."""
    textos, categorias = generar()
    modelo = make_pipeline(
        # Letras sueltas agrupadas (2 a 5): toleran tildes, plurales y palabras que no estaban en la lista.
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True, strip_accents="unicode"),
        LogisticRegression(max_iter=2000, random_state=0),
    )
    modelo.fit(textos, categorias)
    return modelo, len(textos)


def cargar_prueba(ruta=RUTA_PRUEBA):
    with open(ruta, encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    return [f["texto"] for f in filas], [f["categoria"] for f in filas]


def predecir_con_reglas(motor, texto):
    """Categoría más frecuente según las palabras clave; None si no encuentra ninguna."""
    prioridad = motor.priorizar(motor.clasificar(texto))
    return prioridad[0] if prioridad else None


def evaluar():
    """Devuelve un diccionario con todos los resultados del experimento."""
    modelo, n_entrenamiento = entrenar()
    textos, reales = cargar_prueba()
    motor = MotorReglas()

    reglas = [predecir_con_reglas(motor, t) for t in textos]
    ml = list(modelo.predict(textos))
    con_clave = [r is not None for r in reglas]     # ¿el texto trae alguna palabra clave de HYDISA?

    def exactitud(predichas, indices):
        indices = list(indices)
        return sum(predichas[i] == reales[i] for i in indices) / len(indices) if indices else 0.0

    todos = range(len(textos))
    con = [i for i in todos if con_clave[i]]
    sin = [i for i in todos if not con_clave[i]]
    return {
        "n_entrenamiento": n_entrenamiento, "n_prueba": len(textos), "n_con_clave": len(con), "n_sin_clave": len(sin),
        "reglas": {"total": exactitud(reglas, todos), "con_clave": exactitud(reglas, con), "sin_clave": exactitud(reglas, sin),
                   "sin_respuesta": sum(r is None for r in reglas)},
        "ml": {"total": exactitud(ml, todos), "con_clave": exactitud(ml, con), "sin_clave": exactitud(ml, sin)},
        "matriz": confusion_matrix(reales, ml, labels=CATEGORIAS).tolist(),
        "informe": classification_report(reales, ml, labels=CATEGORIAS, zero_division=0),
        "errores_ml": [(textos[i], reales[i], ml[i]) for i in todos if ml[i] != reales[i]],
        "modelo": modelo,
        "distribucion_entrenamiento": dict(Counter(generar()[1])),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")        # para que la consola de Windows muestre las tildes
    r = evaluar()
    pct = lambda x: f"{x * 100:.1f} %"
    print(f"Entrenamiento: {r['n_entrenamiento']} frases sintéticas | Prueba: {r['n_prueba']} frases escritas a mano")
    print(f"De las {r['n_prueba']} frases de prueba, {r['n_con_clave']} traen una palabra clave de HYDISA y {r['n_sin_clave']} no.\n")
    print(f"{'':28}{'Motor de reglas':>18}{'Modelo ML':>14}")
    print(f"{'Exactitud total':28}{pct(r['reglas']['total']):>18}{pct(r['ml']['total']):>14}")
    print(f"{'Frases con palabra clave':28}{pct(r['reglas']['con_clave']):>18}{pct(r['ml']['con_clave']):>14}")
    print(f"{'Frases sin palabra clave':28}{pct(r['reglas']['sin_clave']):>18}{pct(r['ml']['sin_clave']):>14}")
    print(f"\nEl motor de reglas no dio ninguna respuesta en {r['reglas']['sin_respuesta']} frases.\n")
    print("Matriz de confusión del modelo (filas = real, columnas = predicho; orden: " + ", ".join(CATEGORIAS) + ")")
    for categoria, fila in zip(CATEGORIAS, r["matriz"]):
        print(f"  {categoria:11}{fila}")
    print("\nInforme por categoría (modelo ML):\n" + r["informe"])
    print("Frases que el modelo clasificó mal:")
    for texto, real, predicha in r["errores_ml"]:
        print(f'  - "{texto}"  real={real}  predicho={predicha}')
    print("\nEjemplo con una frase nueva:")
    for frase in ("Últimamente no puedo dormir y estoy muy nervioso", "Me cuesta mucho concentrarme en el trabajo"):
        probabilidades = r["modelo"].predict_proba([frase])[0]
        mejor = max(zip(r["modelo"].classes_, probabilidades), key=lambda par: par[1])
        print(f'  "{frase}" -> {mejor[0]} ({mejor[1] * 100:.0f} % de confianza)')


if __name__ == "__main__":
    main()

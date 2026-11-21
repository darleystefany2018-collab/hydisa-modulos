"""Genera el conjunto de ENTRENAMIENTO (sintético) para el ejercicio de Machine Learning.

No hay un conjunto de reportes reales etiquetados, así que se arman frases combinando expresiones
típicas de cada categoría de bienestar con plantillas. Es una decisión de ejercicio demostrativo:
sirve para ver cómo funciona un clasificador, no para medir su desempeño con personas reales.
"""
import random

EXPRESIONES = {
    "Físico": [
        "poco descanso por las noches", "dificultad para dormir", "cansancio al despertar",
        "dolor muscular después de entrenar", "falta de actividad física", "poca hidratación durante el día",
        "sedentarismo", "tensión en el cuello y la espalda", "caminar muy poco", "la energía física baja",
        "el sueño interrumpido", "rigidez en el cuerpo", "malos hábitos de alimentación", "fatiga corporal",
        "no moverme lo suficiente", "molestias en las piernas", "pesadez en el cuerpo", "falta de ejercicio",
        "dormir pocas horas", "tomar poca agua", "dolores de espalda", "pasar el día sentado",
    ],
    "Emocional": [
        "estrés constante", "ansiedad antes de dormir", "tristeza sin motivo", "irritabilidad con la familia",
        "preocupación excesiva", "cambios de ánimo", "nerviosismo", "sensación de agobio", "miedo al futuro",
        "soledad", "frustración en el trabajo", "llanto frecuente", "dificultad para calmarme",
        "emociones intensas", "angustia", "desánimo", "enojo con facilidad", "inseguridad",
        "culpa constante", "sentirme abrumado", "tensión emocional", "temor a fallar",
    ],
    "Mental": [
        "falta de concentración", "dificultad para enfocarme en el estudio", "olvidos frecuentes",
        "la mente acelerada con muchos pensamientos", "poca claridad para decidir", "distracción constante",
        "problemas de memoria", "bloqueo mental", "dificultad para organizar ideas",
        "pensamientos repetitivos", "problemas para mantener la atención", "confusión al tomar decisiones",
        "agotamiento mental", "no lograr enfocarme", "olvidar tareas", "falta de claridad mental",
        "dificultad para aprender cosas nuevas", "perder el hilo de lo que leo", "mente dispersa",
    ],
    "Energético": [
        "sensación de bloqueo de energía", "falta de armonía en el hogar", "desequilibrio en mi vitalidad",
        "baja frecuencia vibratoria", "necesidad de equilibrio interior", "energía estancada",
        "falta de coherencia entre lo que pienso y hago", "vitalidad apagada", "campo energético débil",
        "ganas de armonizar mis chakras", "ambiente cargado", "meditación para reequilibrarme",
        "frecuencias de bienestar", "falta de coherencia energética", "recargar mi energía vital",
        "falta de armonía", "desequilibrio energético", "flujo de energía bloqueado", "energía vital baja",
    ],
}

PLANTILLAS = [
    "Últimamente siento {x}.", "En mi reporte aparece {x}.", "Me preocupa {x}.", "Desde hace semanas noto {x}.",
    "El informe menciona {x} como algo frecuente.", "Quiero mejorar {x}.", "Tengo {x}.",
    "Se observa {x} en los últimos días.", "Sufro de {x}.", "Esta semana he tenido {x}.",
]


def generar(semilla=7):
    """Devuelve (textos, categorias): todas las combinaciones expresión x plantilla, mezcladas."""
    azar = random.Random(semilla)
    textos, categorias = [], []
    for categoria, expresiones in EXPRESIONES.items():
        for expresion in expresiones:
            for plantilla in PLANTILLAS:
                textos.append(plantilla.format(x=expresion))
                categorias.append(categoria)
    orden = list(range(len(textos)))
    azar.shuffle(orden)
    return [textos[i] for i in orden], [categorias[i] for i in orden]

# Ejercicios de tecnologías emergentes (Actividad 4 del punto 3.3)

Cuatro ejercicios demostrativos, aislados del producto: no modifican HYDISA ni sus datos.
Se ejecutan desde la carpeta del proyecto (la que contiene `hydisa/` y `servidor.py`).

| Tecnología | Ejecutar | Necesita |
| --- | --- | --- |
| Machine Learning | `py -m ejercicios_emergentes.ml.clasificador` | `py -m pip install scikit-learn` |
| Blockchain | `py -m ejercicios_emergentes.blockchain.demo_cadena` | nada extra |
| IoT | `py -m ejercicios_emergentes.iot.demo_iot` | nada extra |
| Nube (AWS S3) | `py -m ejercicios_emergentes.nube_aws.demo_simulacro` (simulacro); real: ver `nube_aws/GUIA_AWS.md` | `reportlab` (ya está); real: `boto3` y cuenta AWS |

Pruebas automáticas: `py -m unittest tests.test_ejercicios_emergentes` (desde la carpeta del proyecto).
Estos ejercicios no emiten diagnósticos ni recomendaciones médicas (regla RN-15 de HYDISA).

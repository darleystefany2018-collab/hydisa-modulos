"""Demostración con un cliente S3 de MENTIRA (no se conecta a AWS): comprueba la lógica del ejercicio.

Ejecutar desde la carpeta del proyecto:   py -m ejercicios_emergentes.nube_aws.demo_simulacro
Para la prueba real contra AWS siga GUIA_AWS.md.
"""
import sys
import tempfile
from pathlib import Path

from reportlab.pdfgen import canvas

from .cliente_falso import ClienteS3Falso
from .subir_reportes_s3 import listar_reportes, subir_reporte, verificar_reporte


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    carpeta = Path(tempfile.mkdtemp())
    pdf = carpeta / "ruta bienestar 1.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 780, "Ruta de bienestar - ejemplo")
    c.save()

    nube, bucket = ClienteS3Falso(), "hydisa-reportes-demo"
    print("SIMULACRO: cliente S3 de mentira, no se usó AWS.\n")
    clave = subir_reporte(nube, bucket, pdf, usuario_id=3)
    print("1. Subido como:", clave)
    print("2. Reportes de la persona 3:", listar_reportes(nube, bucket, 3))
    print("3. Reportes de la persona 4 (otra carpeta):", listar_reportes(nube, bucket, 4))
    print("4. Verificación del archivo guardado:", "íntegro" if verificar_reporte(nube, bucket, clave) else "ALTERADO")
    nube.corromper(bucket, clave)
    print("5. Verificación tras alterar un byte en la 'nube':", "íntegro" if verificar_reporte(nube, bucket, clave) else "ALTERADO")
    texto = carpeta / "notas.txt"
    texto.write_text("no soy pdf")
    try:
        subir_reporte(nube, bucket, texto, 3)
    except Exception as error:
        print("6. Intento de subir un .txt ->", error)


if __name__ == "__main__":
    main()

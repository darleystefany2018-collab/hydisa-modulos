"""Ejercicio de nube (AWS): guardar en Amazon S3 los PDF de ruta de bienestar que genera HYDISA.

Qué hace:
  subir     valida el PDF con las mismas reglas de HYDISA (ServicioPDF), calcula su huella SHA-256 y lo sube a un
            bucket de S3 cifrado en el servidor (AES-256), con la huella guardada como metadato.
  listar    muestra los reportes que una persona tiene en el bucket.
  verificar descarga el archivo y comprueba que su huella sigue igual (que nadie lo cambió).

Decisiones de diseño:
  - Las funciones reciben el `cliente` S3 como parámetro: así se prueban con un cliente de mentira
    (cliente_falso.py) y en la vida real se les pasa el de boto3 (crear_cliente_real).
  - Las credenciales de AWS NUNCA van en el código ni en el repositorio: boto3 las toma de las variables de
    entorno o del archivo de AWS CLI (`aws configure`). Ver GUIA_AWS.md.
  - Cada persona tiene su carpeta (prefijo) dentro del bucket: reportes/usuario-<id>/...

Ejecutar desde la carpeta del proyecto (con boto3 instalado y credenciales configuradas):
  py -m ejercicios_emergentes.nube_aws.subir_reportes_s3 subir ruta\\reporte.pdf --usuario 3 --bucket mi-bucket
"""
import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

from hydisa.servicio_pdf import ServicioPDF


def sha256_archivo(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def prefijo_usuario(usuario_id):
    return f"reportes/usuario-{int(usuario_id)}/"


def construir_clave(usuario_id, ruta, huella):
    """Nombre del objeto en S3: carpeta de la persona + inicio de la huella + nombre limpio del archivo."""
    nombre = re.sub(r"[^A-Za-z0-9._-]", "_", Path(ruta).name)
    return f"{prefijo_usuario(usuario_id)}{huella[:12]}-{nombre}"


def subir_reporte(cliente, bucket, ruta, usuario_id):
    """Valida y sube el PDF. Devuelve la clave del objeto. Lanza ArchivoInvalidoError si el PDF no es válido."""
    ServicioPDF().validar(ruta)                       # solo .pdf real, tamaño máximo, etc. (mismas reglas que HYDISA)
    huella = sha256_archivo(ruta)
    clave = construir_clave(usuario_id, ruta, huella)
    cliente.put_object(
        Bucket=bucket, Key=clave, Body=Path(ruta).read_bytes(), ContentType="application/pdf",
        ServerSideEncryption="AES256", Metadata={"sha256": huella, "usuario": str(int(usuario_id))})
    return clave


def listar_reportes(cliente, bucket, usuario_id):
    """Lista [(clave, tamaño en bytes)] de los reportes de una persona."""
    respuesta = cliente.list_objects_v2(Bucket=bucket, Prefix=prefijo_usuario(usuario_id))
    return [(o["Key"], o["Size"]) for o in respuesta.get("Contents", [])]


def verificar_reporte(cliente, bucket, clave):
    """True si el archivo guardado en la nube conserva la huella con la que se subió."""
    objeto = cliente.get_object(Bucket=bucket, Key=clave)
    contenido = objeto["Body"].read()
    return hashlib.sha256(contenido).hexdigest() == objeto["Metadata"].get("sha256")


def crear_cliente_real():
    """Cliente de AWS S3 con boto3 (se importa aquí para no exigir boto3 en las pruebas)."""
    try:
        import boto3
    except ImportError:
        sys.exit("Falta boto3. Instálalo con:  py -m pip install boto3")
    return boto3.client("s3")                          # credenciales: variables de entorno o `aws configure`


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Reportes de HYDISA en Amazon S3")
    ap.add_argument("accion", choices=["subir", "listar", "verificar"])
    ap.add_argument("objetivo", nargs="?", help="subir: ruta del PDF | verificar: clave del objeto")
    ap.add_argument("--usuario", type=int, default=1, help="id de la persona dueña del reporte")
    ap.add_argument("--bucket", default=os.getenv("HYDISA_S3_BUCKET"), help="nombre del bucket (o variable HYDISA_S3_BUCKET)")
    a = ap.parse_args()
    if not a.bucket:
        sys.exit("Indica el bucket con --bucket o con la variable HYDISA_S3_BUCKET.")
    cliente = crear_cliente_real()
    if a.accion == "subir":
        print("Subido:", subir_reporte(cliente, a.bucket, a.objetivo, a.usuario))
    elif a.accion == "listar":
        for clave, tamano in listar_reportes(cliente, a.bucket, a.usuario):
            print(f"{tamano:>9} bytes  {clave}")
    else:
        print("Íntegro" if verificar_reporte(cliente, a.bucket, a.objetivo) else "ALTERADO: la huella no coincide")


if __name__ == "__main__":
    main()

# Guía: probar el ejercicio contra AWS real (Amazon S3)

El código de `subir_reportes_s3.py` solo se probó con un cliente de mentira (`demo_simulacro.py`). Para tener
evidencia real, sigue estos pasos con tu propia cuenta de AWS y toma capturas de pantalla.

## 1. Preparar AWS (una sola vez)
1. Crea una cuenta en aws.amazon.com (pide tarjeta; revisa las condiciones de la capa gratuita vigentes).
2. En la consola abre **S3 → Create bucket**. Nombre único (por ejemplo `hydisa-reportes-tunombre`).
   Deja activado **Block all public access** y el cifrado por defecto.
3. En **IAM → Users** crea un usuario (por ejemplo `hydisa-s3`) **sin** acceso a la consola y adjúntale esta política
   (cambia `NOMBRE-DEL-BUCKET`). Así solo puede usar ese bucket:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::NOMBRE-DEL-BUCKET/reportes/*" },
    { "Effect": "Allow", "Action": ["s3:ListBucket"], "Resource": "arn:aws:s3:::NOMBRE-DEL-BUCKET" }
  ]
}
```
4. En ese usuario crea una **clave de acceso** (Access key). Guárdala; AWS solo la muestra una vez.
   **Nunca** la pegues en el código, en el chat ni en GitHub. No uses la cuenta raíz.

## 2. Configurar tu computador
```
py -m pip install boto3
```
Credenciales (elige una):
- Con AWS CLI: `aws configure` y escribe la clave, el secreto y tu región (por ejemplo `us-east-1`).
- O con variables de entorno en esa ventana de PowerShell:
  `$env:AWS_ACCESS_KEY_ID="..."; $env:AWS_SECRET_ACCESS_KEY="..."; $env:AWS_DEFAULT_REGION="us-east-1"`

## 3. Ejecutar (desde la carpeta del proyecto)
```
py -m ejercicios_emergentes.nube_aws.subir_reportes_s3 subir ruta\a\tu_reporte.pdf --usuario 1 --bucket NOMBRE-DEL-BUCKET
py -m ejercicios_emergentes.nube_aws.subir_reportes_s3 listar --usuario 1 --bucket NOMBRE-DEL-BUCKET
py -m ejercicios_emergentes.nube_aws.subir_reportes_s3 verificar reportes/usuario-1/<clave que salió al subir> --bucket NOMBRE-DEL-BUCKET
```
El PDF puede ser uno exportado por HYDISA (botón "Exportar PDF"; queda en la carpeta `datos/reportes`).

## 4. Evidencias para el informe
- Captura de la consola de S3 con el objeto dentro de `reportes/usuario-1/`.
- Captura de la pestaña **Properties** del objeto mostrando el cifrado AES-256 y el metadato `sha256`.
- Captura de la terminal con los tres comandos.

## 5. Limpiar para no generar costos
Borra el objeto y el bucket, y en IAM desactiva y elimina la clave de acceso del usuario `hydisa-s3`.

"""Cliente de S3 de MENTIRA con la misma forma que el de boto3 (put_object, get_object, list_objects_v2).

Sirve para probar la lógica del ejercicio sin internet ni cuenta de AWS. OJO: no prueba AWS en sí; solo
demuestra que nuestro código llama bien a esas tres operaciones y reacciona bien a lo que devuelven.
"""
import io


class ClienteS3Falso:
    def __init__(self):
        self.objetos = {}                                 # (bucket, clave) -> dict con los datos guardados

    def put_object(self, Bucket, Key, Body, **datos):
        self.objetos[(Bucket, Key)] = {"Body": bytes(Body), **datos}
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objetos:
            raise KeyError("NoSuchKey")
        o = self.objetos[(Bucket, Key)]
        return {"Body": io.BytesIO(o["Body"]), "Metadata": dict(o.get("Metadata", {})), "ContentLength": len(o["Body"])}

    def list_objects_v2(self, Bucket, Prefix=""):
        contenidos = [{"Key": k, "Size": len(o["Body"])} for (b, k), o in sorted(self.objetos.items())
                      if b == Bucket and k.startswith(Prefix)]
        return {"KeyCount": len(contenidos), **({"Contents": contenidos} if contenidos else {})}

    def corromper(self, Bucket, Key):
        """Solo para la demostración: cambia un byte del archivo guardado, como si alguien lo hubiera alterado."""
        o = self.objetos[(Bucket, Key)]
        o["Body"] = o["Body"][:-1] + bytes([o["Body"][-1] ^ 1])

"""Ejercicio de Blockchain: cadena de bloques para auditar los eventos de la agenda de HYDISA.

Qué es: una lista de bloques donde cada uno guarda el hash (SHA-256) del anterior. Si alguien cambia un
evento viejo, el hash de ese bloque cambia, deja de coincidir con el que guarda el siguiente y se detecta.
Se añade una "prueba de trabajo" sencilla (el hash debe empezar con ceros) para que rehacer la cadena cueste.

Alcance (ejercicio demostrativo): la cadena vive en un solo computador, no hay red de nodos ni consenso, por lo
que protege contra manipulación DETECTABLE, no contra alguien que rehaga toda la cadena y su copia.
No se guardan datos personales: solo identificadores numéricos, fecha y hora de la cita.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def _calcular_hash(indice, marca_tiempo, evento, hash_anterior, nonce):
    """SHA-256 de los datos del bloque en un formato fijo (así el mismo contenido da siempre el mismo hash)."""
    contenido = json.dumps([indice, marca_tiempo, evento, hash_anterior, nonce],
                           sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()


class Bloque:
    def __init__(self, indice, marca_tiempo, evento, hash_anterior, nonce, hash_bloque):
        self.indice, self.marca_tiempo, self.evento = indice, marca_tiempo, evento
        self.hash_anterior, self.nonce, self.hash = hash_anterior, nonce, hash_bloque

    def a_dict(self):
        return {"indice": self.indice, "marca_tiempo": self.marca_tiempo, "evento": self.evento,
                "hash_anterior": self.hash_anterior, "nonce": self.nonce, "hash": self.hash}

    def recalcular(self):
        return _calcular_hash(self.indice, self.marca_tiempo, self.evento, self.hash_anterior, self.nonce)


class CadenaAuditoria:
    def __init__(self, dificultad=3, ahora=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")):
        self.dificultad = dificultad            # cantidad de ceros iniciales que exige la prueba de trabajo
        self._ahora = ahora
        self.bloques = []
        self._minar({"tipo": "genesis"}, "0" * 64)

    def _minar(self, evento, hash_anterior):
        """Prueba de trabajo: prueba valores de `nonce` hasta que el hash empiece con `dificultad` ceros."""
        indice, marca, nonce = len(self.bloques), self._ahora(), 0
        while True:
            h = _calcular_hash(indice, marca, evento, hash_anterior, nonce)
            if h.startswith("0" * self.dificultad):
                self.bloques.append(Bloque(indice, marca, evento, hash_anterior, nonce, h))
                return self.bloques[-1]
            nonce += 1

    def agregar(self, evento):
        """Registra un evento (diccionario) como un bloque nuevo al final de la cadena."""
        return self._minar(evento, self.bloques[-1].hash)

    def verificar(self):
        """Devuelve (True, None) si la cadena está íntegra, o (False, indice_del_primer_bloque_dañado, motivo)."""
        for i, b in enumerate(self.bloques):
            if b.recalcular() != b.hash:
                return False, b.indice, "el contenido del bloque no coincide con su hash"
            if not b.hash.startswith("0" * self.dificultad):
                return False, b.indice, "el bloque no cumple la prueba de trabajo"
            if i > 0 and b.hash_anterior != self.bloques[i - 1].hash:
                return False, b.indice, "no está enlazado con el bloque anterior"
        return True, None, None

    def guardar(self, ruta):
        Path(ruta).write_text(json.dumps([b.a_dict() for b in self.bloques], ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def cargar(cls, ruta, dificultad=3):
        cadena = cls.__new__(cls)
        cadena.dificultad, cadena._ahora = dificultad, None
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        cadena.bloques = [Bloque(d["indice"], d["marca_tiempo"], d["evento"], d["hash_anterior"], d["nonce"], d["hash"])
                          for d in datos]
        return cadena

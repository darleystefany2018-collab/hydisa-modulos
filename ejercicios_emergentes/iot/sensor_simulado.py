"""Ejercicio de IoT: dispositivo de bienestar SIMULADO (no hay hardware real).

Imita una pulsera que cada día mide horas de sueño, pasos y vasos de agua y envía la lectura en JSON al
receptor de HYDISA. Los datos se generan al azar con una semilla fija, así los resultados se pueden repetir.
"""
import json
import random
import urllib.error
import urllib.request
from datetime import date, timedelta


class SensorSimulado:
    def __init__(self, dispositivo_id, clave, semilla=2026):
        self.dispositivo_id, self.clave = dispositivo_id, clave
        self._azar = random.Random(semilla)

    def medir(self, dia):
        """Una lectura diaria con valores verosímiles (con algunos días malos para que haya sugerencias)."""
        return {
            "dispositivo_id": self.dispositivo_id,
            "marca_tiempo": dia.isoformat(),
            "horas_sueno": round(min(max(self._azar.gauss(6.3, 1.4), 0), 12), 1),
            "pasos": int(min(max(self._azar.gauss(6000, 2800), 0), 40000)),
            "vasos_agua": int(min(max(self._azar.gauss(6, 2.2), 0), 20)),
        }

    def enviar(self, base_url, lectura, clave=None):
        """POST /lecturas con la lectura en JSON. Devuelve (código HTTP, respuesta JSON)."""
        peticion = urllib.request.Request(
            base_url + "/lecturas", data=json.dumps(lectura).encode("utf-8"), method="POST",
            headers={"Content-Type": "application/json", "X-Clave-Dispositivo": self.clave if clave is None else clave})
        try:
            with urllib.request.urlopen(peticion, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def dias(self, cantidad, hasta=None):
        hasta = hasta or date.today()
        return [hasta - timedelta(days=n) for n in range(cantidad - 1, -1, -1)]

"""Ejercicio de IoT: receptor que recibe lecturas del dispositivo, las valida, las guarda y sugiere hábitos.

  POST /lecturas              recibe una lectura (JSON). Exige la cabecera X-Clave-Dispositivo.
  GET  /resumen?dispositivo=  promedios y cantidad de lecturas de un dispositivo.

Reglas de HYDISA que se respetan: la información es de bienestar, NO es un diagnóstico (RN-15), y las
sugerencias salen de las actividades que ya existen en el motor de reglas. Los umbrales de abajo son valores
de demostración, no criterios médicos. En un producto real el protocolo típico sería MQTT; aquí se usa
HTTP + JSON para repetir lo que ya hace la API de HYDISA.
"""
import hmac
import json
import sqlite3
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from hydisa.motor_reglas import ACTIVIDADES

UMBRAL_SUENO_H, UMBRAL_PASOS, UMBRAL_AGUA = 6, 5000, 6
LIMITES = {"horas_sueno": (0, 24), "pasos": (0, 100000), "vasos_agua": (0, 30)}
AVISO = "Información de bienestar; no es un diagnóstico ni una recomendación médica."


def sugerencias(lectura):
    """Reglas simples: cada hábito bajo el umbral devuelve una actividad de la categoría Físico."""
    fisico = ACTIVIDADES["Físico"]
    resultado = []
    if lectura["horas_sueno"] < UMBRAL_SUENO_H:
        resultado.append({"motivo": f"Dormiste {lectura['horas_sueno']} h", "actividad": fisico[1]})
    if lectura["pasos"] < UMBRAL_PASOS:
        resultado.append({"motivo": f"Diste {lectura['pasos']} pasos", "actividad": fisico[0]})
    if lectura["vasos_agua"] < UMBRAL_AGUA:
        resultado.append({"motivo": f"Tomaste {lectura['vasos_agua']} vaso(s) de agua",
                          "actividad": "Lleva una botella de agua y bebe a lo largo del día."})
    return resultado


def validar(datos):
    """Devuelve el texto del problema, o None si la lectura es válida."""
    if not isinstance(datos, dict):
        return "El cuerpo debe ser un objeto JSON."
    if not isinstance(datos.get("dispositivo_id"), str) or not datos["dispositivo_id"].strip():
        return "Falta el dispositivo_id."
    try:
        datetime.fromisoformat(str(datos.get("marca_tiempo")))
    except ValueError:
        return "La marca_tiempo debe ser una fecha ISO (AAAA-MM-DD)."
    for campo, (minimo, maximo) in LIMITES.items():
        valor = datos.get(campo)
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            return f"{campo} debe ser un número."
        if not minimo <= valor <= maximo:
            return f"{campo} debe estar entre {minimo} y {maximo}."
    return None


class AlmacenLecturas:
    """Guarda las lecturas en SQLite (en memoria por defecto) con un candado para varios hilos."""

    def __init__(self, ruta=":memory:"):
        self._bd = sqlite3.connect(ruta, check_same_thread=False)
        self._candado = threading.Lock()
        self._bd.execute("""CREATE TABLE IF NOT EXISTS lecturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT, dispositivo_id TEXT NOT NULL, marca_tiempo TEXT NOT NULL,
            horas_sueno REAL NOT NULL, pasos INTEGER NOT NULL, vasos_agua INTEGER NOT NULL)""")

    def guardar(self, d):
        with self._candado:
            cursor = self._bd.execute(
                "INSERT INTO lecturas (dispositivo_id, marca_tiempo, horas_sueno, pasos, vasos_agua) VALUES (?,?,?,?,?)",
                (d["dispositivo_id"], d["marca_tiempo"], d["horas_sueno"], int(d["pasos"]), int(d["vasos_agua"])))
            self._bd.commit()
            return cursor.lastrowid

    def resumen(self, dispositivo_id):
        with self._candado:
            fila = self._bd.execute(
                "SELECT COUNT(*), AVG(horas_sueno), AVG(pasos), AVG(vasos_agua) FROM lecturas WHERE dispositivo_id = ?",
                (dispositivo_id,)).fetchone()
        n = fila[0]
        return {"dispositivo_id": dispositivo_id, "lecturas": n,
                "promedio_horas_sueno": round(fila[1], 1) if n else None,
                "promedio_pasos": round(fila[2]) if n else None,
                "promedio_vasos_agua": round(fila[3], 1) if n else None}


def crear_receptor(clave, almacen=None, puerto=0):
    """Crea (sin iniciar) el servidor HTTP del receptor. puerto=0 elige uno libre."""
    almacen = almacen or AlmacenLecturas()

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *args):               # sin ruido en la consola
            pass

        def _responder(self, codigo, datos):
            cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def _autorizado(self):
            # compare_digest evita filtrar la clave por diferencias de tiempo en la comparación
            return hmac.compare_digest(self.headers.get("X-Clave-Dispositivo", ""), clave)

        def do_POST(self):
            if urlparse(self.path).path != "/lecturas":
                return self._responder(404, {"error": "Ruta no encontrada."})
            if not self._autorizado():
                return self._responder(401, {"error": "Clave de dispositivo inválida."})
            try:
                largo = int(self.headers.get("Content-Length", 0))
                datos = json.loads(self.rfile.read(min(largo, 10_000)) or b"null")
            except (ValueError, json.JSONDecodeError):
                return self._responder(400, {"error": "El cuerpo no es JSON válido."})
            problema = validar(datos)
            if problema:
                return self._responder(400, {"error": problema})
            self._responder(201, {"id": almacen.guardar(datos), "sugerencias": sugerencias(datos), "aviso": AVISO})

        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/resumen":
                return self._responder(404, {"error": "Ruta no encontrada."})
            if not self._autorizado():
                return self._responder(401, {"error": "Clave de dispositivo inválida."})
            dispositivo = parse_qs(url.query).get("dispositivo", [""])[0]
            self._responder(200, almacen.resumen(dispositivo))

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
    servidor.almacen = almacen
    return servidor

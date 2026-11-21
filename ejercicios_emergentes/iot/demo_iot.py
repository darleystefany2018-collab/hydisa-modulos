"""Demostración IoT: un dispositivo simulado envía 7 días de lecturas al receptor y se consulta el resumen.

Ejecutar desde la carpeta del proyecto:   py -m ejercicios_emergentes.iot.demo_iot
"""
import json
import secrets
import sys
import threading
import urllib.request

from .receptor import crear_receptor
from .sensor_simulado import SensorSimulado


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    clave = secrets.token_urlsafe(16)               # clave compartida del dispositivo (en la vida real, de un .env)
    servidor = crear_receptor(clave)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{servidor.server_port}"
    sensor = SensorSimulado("pulsera-01", clave)

    print("Envío de 7 días de lecturas del dispositivo simulado 'pulsera-01':\n")
    for dia in sensor.dias(7):
        lectura = sensor.medir(dia)
        codigo, r = sensor.enviar(base, lectura)
        print(f"  {lectura['marca_tiempo']}  sueño={lectura['horas_sueno']:>4} h  pasos={lectura['pasos']:>5}  "
              f"agua={lectura['vasos_agua']:>2}  -> HTTP {codigo}, {len(r['sugerencias'])} sugerencia(s)")
        for s in r["sugerencias"]:
            print(f"        · {s['motivo']}: {s['actividad']}")

    print("\nPruebas de seguridad y validación:")
    malo = {**sensor.medir(sensor.dias(1)[0]), "horas_sueno": 99}
    print("  Lectura con sueño de 99 h        ->", sensor.enviar(base, malo)[0], sensor.enviar(base, malo)[1]["error"])
    print("  Clave de dispositivo incorrecta  ->", sensor.enviar(base, sensor.medir(sensor.dias(1)[0]), clave="otra")[0])

    peticion = urllib.request.Request(base + "/resumen?dispositivo=pulsera-01", headers={"X-Clave-Dispositivo": clave})
    with urllib.request.urlopen(peticion, timeout=10) as r:
        print("\nResumen guardado en la base de datos:\n ", json.dumps(json.loads(r.read()), ensure_ascii=False))
    servidor.shutdown()
    servidor.server_close()


if __name__ == "__main__":
    main()

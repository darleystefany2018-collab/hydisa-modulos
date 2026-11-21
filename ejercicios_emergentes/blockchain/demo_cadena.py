"""Demostración: cada acción real sobre la agenda de HYDISA queda registrada en la cadena y luego se
intenta manipular un registro para comprobar que se detecta.

Ejecutar desde la carpeta del proyecto:   py -m ejercicios_emergentes.blockchain.demo_cadena
"""
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

from hydisa.base_datos import BaseDatos
from hydisa.servicio_sesiones import ServicioSesiones
from hydisa.servicio_usuarios import ServicioUsuarios

from .cadena import CadenaAuditoria


def simular_agenda(cadena):
    """Usa el servicio de agenda REAL de HYDISA (base en memoria) y registra cada acción en la cadena."""
    bd = BaseDatos(":memory:")
    usuarios = ServicioUsuarios(bd)
    usuarios.asegurar_administrador("ClaveAdmin123")
    admin = usuarios.iniciar_sesion("hydisa123@gmail.com", "ClaveAdmin123")
    ana = usuarios.registrar("Ana", "ana@mail.com", "clave12345")
    agenda = ServicioSesiones(bd)
    fecha = (date.today() + timedelta(days=2)).isoformat()

    def registrar(tipo, usuario, bloque):
        cadena.agregar({"tipo": tipo, "usuario_id": usuario.id, "bloque_id": bloque["id"],
                        "fecha": bloque["fecha"], "inicio": bloque["inicio"], "fin": bloque["fin"]})

    publicados = agenda.publicar_rango(admin, fecha, "09:00", "10:00")["creados"]      # 2 bloques de 30 min
    for b in publicados:
        registrar("publicada", admin, b)
    registrar("reservada", ana, agenda.reservar(ana, publicados[0]["id"], "Hábitos de descanso"))
    resultado = agenda.reprogramar(admin, publicados[0]["id"], publicados[1]["id"])
    registrar("reprogramada", admin, resultado["nueva"])
    registrar("cancelada", admin, agenda.cancelar_cita(admin, publicados[1]["id"]))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cadena = CadenaAuditoria(dificultad=3)
    simular_agenda(cadena)
    print(f"Cadena creada con {len(cadena.bloques)} bloques (el primero es el bloque génesis).\n")
    for b in cadena.bloques:
        print(f"  #{b.indice}  {b.evento.get('tipo', ''):12} nonce={b.nonce:<6} hash={b.hash[:16]}…  anterior={b.hash_anterior[:8]}…")
    print("\nVerificación inicial:", cadena.verificar()[0] and "cadena íntegra")

    ruta = Path(tempfile.gettempdir()) / "cadena_hydisa.json"
    cadena.guardar(ruta)
    copia = CadenaAuditoria.cargar(ruta)
    print(f"Guardada y cargada de nuevo desde {ruta.name}: {'íntegra' if copia.verificar()[0] else 'DAÑADA'}")

    print("\nAtaque 1: cambiar la persona de una reserva (bloque #3) sin tocar nada más")
    copia.bloques[3].evento["usuario_id"] = 99
    ok, indice, motivo = copia.verificar()
    print(f"  Resultado: {'íntegra' if ok else f'DETECTADO en el bloque #{indice}: {motivo}'}")

    print("\nAtaque 2: cambiar el evento y recalcular el hash de ese bloque (sin rehacer la prueba de trabajo)")
    copia.bloques[3].hash = copia.bloques[3].recalcular()
    ok, indice, motivo = copia.verificar()
    print(f"  Resultado: {'íntegra' if ok else f'DETECTADO en el bloque #{indice}: {motivo}'}")

    print("\nAtaque 3: cambiar el evento y rehacer también la prueba de trabajo de ese bloque (pero no los siguientes)")
    b = copia.bloques[3]
    b.nonce = 0
    while True:                                   # lo que haría un atacante paciente: volver a "minar" el bloque
        b.hash = b.recalcular()
        if b.hash.startswith("0" * copia.dificultad):
            break
        b.nonce += 1
    ok, indice, motivo = copia.verificar()
    print(f"  Resultado: {'íntegra' if ok else f'DETECTADO en el bloque #{indice}: {motivo}'}")


if __name__ == "__main__":
    main()

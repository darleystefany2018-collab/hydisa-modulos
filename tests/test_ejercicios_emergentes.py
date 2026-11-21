"""Pruebas de los ejercicios de tecnologías emergentes (Actividad 4): blockchain, IoT, nube (S3) y ML."""
import importlib.util
import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from reportlab.pdfgen import canvas

from ejercicios_emergentes.blockchain.cadena import CadenaAuditoria
from ejercicios_emergentes.iot.receptor import crear_receptor, sugerencias, validar
from ejercicios_emergentes.iot.sensor_simulado import SensorSimulado
from ejercicios_emergentes.nube_aws.cliente_falso import ClienteS3Falso
from ejercicios_emergentes.nube_aws.subir_reportes_s3 import (construir_clave, listar_reportes, subir_reporte,
                                                              verificar_reporte)
from hydisa.excepciones import ArchivoInvalidoError


class PruebasBlockchain(unittest.TestCase):
    def setUp(self):
        self.cadena = CadenaAuditoria(dificultad=2)           # dificultad baja para que las pruebas sean rápidas
        for n in range(3):
            self.cadena.agregar({"tipo": "reservada", "usuario_id": n, "bloque_id": 10 + n})

    def test_cadena_nueva_es_integra_y_cada_bloque_apunta_al_anterior(self):
        self.assertEqual(self.cadena.verificar(), (True, None, None))
        for anterior, actual in zip(self.cadena.bloques, self.cadena.bloques[1:]):
            self.assertEqual(actual.hash_anterior, anterior.hash)

    def test_cambiar_un_evento_se_detecta_en_ese_bloque(self):
        self.cadena.bloques[2].evento["usuario_id"] = 99
        ok, indice, _ = self.cadena.verificar()
        self.assertEqual((ok, indice), (False, 2))

    def test_rehacer_solo_ese_bloque_se_detecta_en_el_siguiente(self):
        b = self.cadena.bloques[2]
        b.evento["usuario_id"] = 99
        b.nonce = 0
        while not b.recalcular().startswith("00"):
            b.nonce += 1
        b.hash = b.recalcular()
        ok, indice, motivo = self.cadena.verificar()
        self.assertEqual((ok, indice), (False, 3))
        self.assertIn("enlazado", motivo)

    def test_guardar_y_cargar_conserva_la_integridad(self):
        ruta = Path(tempfile.mkdtemp()) / "cadena.json"
        self.cadena.guardar(ruta)
        self.assertTrue(CadenaAuditoria.cargar(ruta, dificultad=2).verificar()[0])


class PruebasIoT(unittest.TestCase):
    LECTURA = {"dispositivo_id": "p1", "marca_tiempo": "2026-11-18", "horas_sueno": 7, "pasos": 8000, "vasos_agua": 8}

    @classmethod
    def setUpClass(cls):
        cls.clave = "clave-de-prueba"
        cls.servidor = crear_receptor(cls.clave)
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.servidor.server_port}"
        cls.sensor = SensorSimulado("p1", cls.clave)

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def test_validacion_de_lecturas(self):
        self.assertIsNone(validar(self.LECTURA))
        for cambio in ({"horas_sueno": 99}, {"pasos": -1}, {"vasos_agua": "mucha"}, {"marca_tiempo": "ayer"},
                       {"dispositivo_id": ""}, {"pasos": True}):
            self.assertIsNotNone(validar({**self.LECTURA, **cambio}), cambio)
        self.assertIsNotNone(validar([1, 2]))

    def test_sugerencias_solo_cuando_el_habito_esta_bajo_el_umbral(self):
        self.assertEqual(sugerencias(self.LECTURA), [])
        malas = {**self.LECTURA, "horas_sueno": 4, "pasos": 1000, "vasos_agua": 2}
        self.assertEqual(len(sugerencias(malas)), 3)

    def test_recibir_una_lectura_valida_la_guarda_y_responde_201(self):
        codigo, r = self.sensor.enviar(self.base, {**self.LECTURA, "horas_sueno": 4})
        self.assertEqual(codigo, 201)
        self.assertEqual(len(r["sugerencias"]), 1)
        self.assertIn("no es un diagnóstico", r["aviso"])

    def test_clave_incorrecta_da_401_y_dato_invalido_da_400(self):
        self.assertEqual(self.sensor.enviar(self.base, self.LECTURA, clave="otra")[0], 401)
        self.assertEqual(self.sensor.enviar(self.base, {**self.LECTURA, "pasos": -5})[0], 400)

    def test_resumen_promedia_las_lecturas_guardadas(self):
        for horas in (6, 8):
            self.sensor.enviar(self.base, {**self.LECTURA, "dispositivo_id": "p2", "horas_sueno": horas})
        peticion = urllib.request.Request(self.base + "/resumen?dispositivo=p2", headers={"X-Clave-Dispositivo": self.clave})
        with urllib.request.urlopen(peticion, timeout=10) as r:
            resumen = json.loads(r.read())
        self.assertEqual((resumen["lecturas"], resumen["promedio_horas_sueno"]), (2, 7.0))


class PruebasNubeS3(unittest.TestCase):
    def setUp(self):
        self.nube, self.bucket = ClienteS3Falso(), "bucket-prueba"
        self.pdf = Path(tempfile.mkdtemp()) / "mi reporte (1).pdf"
        lienzo = canvas.Canvas(str(self.pdf))
        lienzo.drawString(72, 780, "ejemplo")
        lienzo.save()

    def test_subir_guarda_cifrado_con_huella_y_en_la_carpeta_de_la_persona(self):
        clave = subir_reporte(self.nube, self.bucket, self.pdf, usuario_id=5)
        self.assertTrue(clave.startswith("reportes/usuario-5/"))
        self.assertNotIn(" ", clave)
        guardado = self.nube.objetos[(self.bucket, clave)]
        self.assertEqual(guardado["ServerSideEncryption"], "AES256")
        self.assertEqual(len(guardado["Metadata"]["sha256"]), 64)

    def test_cada_persona_solo_lista_lo_suyo(self):
        subir_reporte(self.nube, self.bucket, self.pdf, 5)
        self.assertEqual(len(listar_reportes(self.nube, self.bucket, 5)), 1)
        self.assertEqual(listar_reportes(self.nube, self.bucket, 6), [])

    def test_verificar_detecta_un_archivo_alterado(self):
        clave = subir_reporte(self.nube, self.bucket, self.pdf, 5)
        self.assertTrue(verificar_reporte(self.nube, self.bucket, clave))
        self.nube.corromper(self.bucket, clave)
        self.assertFalse(verificar_reporte(self.nube, self.bucket, clave))

    def test_rechaza_archivos_que_no_son_pdf(self):
        falso = self.pdf.with_name("notas.txt")
        falso.write_text("hola")
        with self.assertRaises(ArchivoInvalidoError):
            subir_reporte(self.nube, self.bucket, falso, 5)
        self.assertEqual(self.nube.objetos, {})

    def test_la_clave_del_objeto_no_lleva_caracteres_peligrosos(self):
        clave = construir_clave(1, "../a b/ñ.pdf", "x" * 64)
        self.assertEqual(clave, "reportes/usuario-1/xxxxxxxxxxxx-_.pdf")


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "scikit-learn no está instalado")
class PruebasML(unittest.TestCase):
    def test_el_modelo_cubre_las_frases_sin_palabra_clave_y_el_motor_de_reglas_no(self):
        from ejercicios_emergentes.ml.clasificador import evaluar
        r = evaluar()
        self.assertEqual(r["n_prueba"], r["n_con_clave"] + r["n_sin_clave"])
        self.assertEqual(r["reglas"]["sin_clave"], 0.0)          # sin palabra clave el motor no responde
        self.assertGreater(r["ml"]["sin_clave"], 0.5)
        self.assertGreater(r["ml"]["total"], r["reglas"]["total"])

    def test_las_predicciones_son_categorias_validas(self):
        from ejercicios_emergentes.ml.clasificador import CATEGORIAS, entrenar
        modelo, _ = entrenar()
        self.assertIn(modelo.predict(["Me cuesta concentrarme en el estudio"])[0], CATEGORIAS)


if __name__ == "__main__":
    unittest.main()

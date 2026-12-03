import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego
from src.configuracion import cargar_configuracion, guardar_configuracion
from src.partida import Partida, PantallaResultado
from src.pantallas import (
    ConfiguracionGraficas,
    PantallaAyuda,
    PantallaCreditos,
    PantallaPuntajes,
)
from src.puntajes import GestorPuntajes


class PruebasFase6(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.juego = Juego(persistir_progreso=False)

    def tearDown(self):
        pygame.quit()

    @staticmethod
    def registro(identificador, puntaje, nivel=1):
        return {
            "id_partida": identificador,
            "nombre": f"Jugador {identificador}",
            "puntaje": puntaje,
            "nivel": nivel,
            "fecha": "2026-01-01T12:00:00-05:00",
            "globos_destruidos": 4,
            "oleadas_completadas": 2,
            "vidas_restantes": 8,
        }

    def test_puntajes_ordena_limita_por_nivel_y_evitan_duplicados(self):
        with tempfile.TemporaryDirectory() as directorio:
            gestor = GestorPuntajes(Path(directorio) / "puntajes.json")
            for indice in range(12):
                self.assertTrue(
                    gestor.registrar(self.registro(f"partida-{indice}", indice))
                )
            self.assertFalse(
                gestor.registrar(self.registro("partida-11", 11))
            )
            mejores = gestor.mejores(1)
            self.assertEqual(len(mejores), 10)
            self.assertEqual(
                [registro["puntaje"] for registro in mejores],
                list(range(11, 1, -1)),
            )
            self.assertEqual(gestor.mejores(2), [])

    def test_puntajes_maneja_archivo_ausente_danado_y_campos_invalidos(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "puntajes.json"
            gestor = GestorPuntajes(ruta)
            self.assertEqual(gestor.cargar(), [])
            ruta.write_text("{", encoding="utf-8")
            self.assertEqual(gestor.cargar(), [])
            ruta.write_text(
                json.dumps([self.registro("valido", 100), {"nombre": ""}]),
                encoding="utf-8",
            )
            self.assertEqual(len(gestor.cargar()), 1)

    def test_configuracion_grafica_guarda_solo_opciones_visuales(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "configuracion.json"
            valores = {
                "pantalla_completa": True,
                "particulas": False,
                "calidad_efectos": "baja",
                "volumen": 0.9,
            }
            self.assertTrue(guardar_configuracion(ruta, valores))
            guardada = json.loads(ruta.read_text(encoding="utf-8"))
            self.assertEqual(
                guardada,
                {
                    "pantalla_completa": True,
                    "particulas": False,
                    "calidad_efectos": "baja",
                },
            )
            self.assertEqual(cargar_configuracion(ruta), guardada)
            ruta.write_text("{", encoding="utf-8")
            self.assertFalse(cargar_configuracion(ruta)["pantalla_completa"])

    def test_pantalla_configuracion_persiste_particulas_y_calidad(self):
        with tempfile.TemporaryDirectory() as directorio:
            self.juego.ruta_configuracion = Path(directorio) / "config.json"
            self.juego.persistir_configuracion = True
            pantalla = ConfiguracionGraficas(self.juego)
            for nombre in ("particulas", "calidad"):
                evento = pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    {"button": 1, "pos": pantalla.botones[nombre].rect.center},
                )
                pantalla.manejar_evento(evento)
            datos = cargar_configuracion(self.juego.ruta_configuracion)
            self.assertFalse(datos["particulas"])
            self.assertEqual(datos["calidad_efectos"], "baja")

    def test_puntaje_final_usa_formula_y_registra_nombre_una_vez(self):
        with tempfile.TemporaryDirectory() as directorio:
            partida = Partida(self.juego)
            self.juego.raiz = Path(directorio)
            partida.globos_destruidos = 7
            partida.oleadas_completadas = 3
            partida.vidas = 5
            self.assertEqual(partida.puntaje, 10 * 7 + 100 * 3 + 50 * 5)
            partida._mostrar_resultado("derrota")
            resultado = self.juego.pantalla_actual
            self.assertIsInstance(resultado, PantallaResultado)
            for caracter in "Valeria":
                resultado.manejar_evento(
                    pygame.event.Event(
                        pygame.KEYDOWN,
                        {"key": ord(caracter.lower()), "unicode": caracter},
                    )
                )
            resultado.manejar_evento(
                pygame.event.Event(
                    pygame.KEYDOWN,
                    {"key": pygame.K_RETURN, "unicode": ""},
                )
            )
            gestor = GestorPuntajes(Path(directorio) / "data" / "puntajes.json")
            registros = gestor.mejores(1)
            self.assertEqual(len(registros), 1)
            self.assertEqual(registros[0]["nombre"], "Valeria")
            self.assertEqual(registros[0]["puntaje"], 620)
            partida._liberar_recursos()

            pantalla_debug = PantallaResultado(
                self.juego,
                "victoria",
                999,
                20,
                1,
                depuracion=True,
                id_partida="sesion-debug",
            )
            self.assertTrue(pantalla_debug.depuracion)
            self.assertTrue(pantalla_debug.puntaje_guardado)
            pantalla_debug.manejar_evento(
                pygame.event.Event(
                    pygame.KEYDOWN,
                    {"key": pygame.K_x, "unicode": "X"},
                )
            )
            self.assertEqual(pantalla_debug.nombre_jugador, "")
            self.assertEqual(len(gestor.mejores(1)), 1)

    def test_pantalla_puntajes_dibuja_tabla(self):
        with tempfile.TemporaryDirectory() as directorio:
            self.juego.raiz = Path(directorio)
            gestor = GestorPuntajes(Path(directorio) / "data" / "puntajes.json")
            gestor.registrar(self.registro("uno", 1234))
            pantalla = PantallaPuntajes(self.juego)
            pantalla.dibujar(pygame.Surface((1280, 720)))
            self.assertEqual(pantalla.gestor.mejores(1)[0]["puntaje"], 1234)

    def test_pantallas_ayuda_creditos_y_configuracion_renderizan(self):
        superficie = pygame.Surface((1280, 720))
        ayuda = PantallaAyuda(self.juego)
        for pagina in range(len(ayuda.PAGINAS)):
            ayuda.pagina = pagina
            ayuda.dibujar(superficie)

        creditos = PantallaCreditos(self.juego)
        creditos.dibujar(superficie)
        self.assertIn("[Nombre integrante 1]", creditos.LINEAS[1])

        configuracion = ConfiguracionGraficas(self.juego)
        configuracion.dibujar(superficie)


if __name__ == "__main__":
    unittest.main()

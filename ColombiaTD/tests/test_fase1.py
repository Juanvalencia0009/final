import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego, cargar_nivel_desbloqueado
from src.pantallas import (
    MenuPrincipal,
    PantallaInformativa,
    SeleccionNivel,
)
from src.partida import Partida


class PruebasNavegacionFase1(unittest.TestCase):
    def setUp(self):
        self.juego = Juego(persistir_progreso=False)
        self.juego.progreso = 1

    def tearDown(self):
        pygame.quit()

    def clic(self, boton):
        evento = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 1, "pos": boton.rect.center},
        )
        self.juego.procesar_evento(evento)

    def tecla(self, codigo):
        self.juego.procesar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": codigo})
        )

    def test_jugar_abre_partida_y_pausa_regresa_a_seleccion(self):
        self.clic(self.juego.pantalla_actual.botones["jugar"])
        self.assertIsInstance(self.juego.pantalla_actual, SeleccionNivel)

        self.clic(self.juego.pantalla_actual.boton_jugar)
        self.assertIsInstance(self.juego.pantalla_actual, Partida)

        self.tecla(pygame.K_ESCAPE)
        self.assertTrue(self.juego.pantalla_actual.pausada)
        self.clic(self.juego.pantalla_actual.boton_menu_pausa)
        self.assertIsInstance(self.juego.pantalla_actual, SeleccionNivel)

        self.tecla(pygame.K_ESCAPE)
        self.assertIsInstance(self.juego.pantalla_actual, MenuPrincipal)

    def test_nivel_bloqueado_no_cambia_la_seleccion(self):
        self.clic(self.juego.pantalla_actual.botones["jugar"])
        seleccion = self.juego.pantalla_actual
        self.clic(seleccion.botones_nivel[1])

        self.assertEqual(seleccion.nivel_seleccionado, 1)
        seleccion.dibujar(self.juego.pantalla)

    def test_nivel_desbloqueado_se_puede_seleccionar(self):
        self.juego.progreso = 2
        self.clic(self.juego.pantalla_actual.botones["jugar"])
        seleccion = self.juego.pantalla_actual
        self.clic(seleccion.botones_nivel[1])
        self.assertEqual(seleccion.nivel_seleccionado, 2)

        self.clic(seleccion.boton_jugar)
        self.assertIsInstance(self.juego.pantalla_actual, Partida)
        self.assertEqual(self.juego.pantalla_actual.identificador_nivel, 2)

    def test_pantallas_informativas_regresan_al_menu(self):
        for opcion, titulo in (
            ("ayuda", "Ayuda"),
            ("puntajes", "Puntajes"),
            ("creditos", "Créditos"),
        ):
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
            self.clic(self.juego.pantalla_actual.botones[opcion])
            self.assertIsInstance(self.juego.pantalla_actual, PantallaInformativa)
            self.assertEqual(self.juego.pantalla_actual.titulo, titulo)
            self.juego.pantalla_actual.dibujar(self.juego.pantalla)
            self.tecla(pygame.K_ESCAPE)
            self.assertIsInstance(self.juego.pantalla_actual, MenuPrincipal)

    def test_opcion_salir_y_evento_cerrar_detienen_el_juego(self):
        self.clic(self.juego.pantalla_actual.botones["salir"])
        self.assertFalse(self.juego.ejecutando)

        self.juego.ejecutando = True
        self.juego.procesar_evento(pygame.event.Event(pygame.QUIT))
        self.assertFalse(self.juego.ejecutando)

    def test_carga_progreso_inexistente_o_danado_desbloquea_nivel_inicial(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "progreso.json"
            self.assertEqual(cargar_nivel_desbloqueado(ruta), 1)

            ruta.write_text("{", encoding="utf-8")
            self.assertEqual(cargar_nivel_desbloqueado(ruta), 1)


if __name__ == "__main__":
    unittest.main()

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego
from src.globo import Globo
from src.oleada import Oleada
from src.partida import Partida, PantallaResultado


class PruebasFase2(unittest.TestCase):
    def setUp(self):
        self.juego = Juego(persistir_progreso=False)
        self.partida = Partida(self.juego)

    def tearDown(self):
        pygame.quit()

    def evento_tecla(self, codigo):
        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": codigo})
        )

    def test_iniciar_oleada_con_espacio_y_con_boton(self):
        self.evento_tecla(pygame.K_SPACE)
        self.assertTrue(self.partida.oleada.activa)

        otra_partida = Partida(self.juego)
        evento = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 1, "pos": otra_partida.boton_iniciar.rect.center},
        )
        otra_partida.manejar_evento(evento)
        self.assertTrue(otra_partida.oleada.activa)

    def test_boton_pausa_puede_pausar_y_reanudar(self):
        evento = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 1, "pos": self.partida.boton_pausa.rect.center},
        )
        self.partida.manejar_evento(evento)
        self.assertTrue(self.partida.pausada)

        self.partida.manejar_evento(evento)
        self.assertFalse(self.partida.pausada)

    def test_nivel_carga_mapa_ruta_y_cinco_oleadas(self):
        nivel = self.partida.nivel
        self.assertEqual(nivel.imagen.get_size(), (960, 720))
        self.assertEqual(nivel.vidas_iniciales, 20)
        self.assertEqual(nivel.monedas_iniciales, 500)
        self.assertEqual(len(nivel.trayectoria), 23)
        self.assertEqual(len(nivel.oleadas), 5)
        self.assertEqual(nivel.trayectoria[0], (0, 245))
        self.assertEqual(nivel.trayectoria[-1], (960, 209))

    def test_globo_se_mueve_con_delta_time_independiente_de_fps(self):
        trayectoria = ((0, 200), (500, 200))
        recursos = self.juego.recursos
        diez_cuadros = Globo("guerrillero", trayectoria, recursos)
        un_cuadro = Globo("guerrillero", trayectoria, recursos)

        for _ in range(10):
            diez_cuadros.actualizar(0.1)
        un_cuadro.actualizar(1.0)

        self.assertAlmostEqual(diez_cuadros.posicion.x, un_cuadro.posicion.x)
        self.assertEqual(diez_cuadros.resistencia, 2)
        self.assertEqual(diez_cuadros.recompensa, 10)
        self.assertEqual(diez_cuadros.vidas_perdidas, 1)

        globo_colombia = Globo("colombia", trayectoria, recursos)
        self.assertEqual(globo_colombia.resistencia, 8)
        self.assertEqual(globo_colombia.vidas_perdidas, 2)

    def test_oleada_respeta_intervalos_y_no_inicia_dos_veces(self):
        nivel = self.partida.nivel
        oleada = Oleada(3, nivel.oleadas[2], nivel, self.juego.recursos)
        self.assertTrue(oleada.iniciar())
        self.assertFalse(oleada.iniciar())

        oleada.actualizar(0)
        self.assertEqual(len(oleada.enemigos), 1)
        oleada.actualizar(1.0)
        self.assertEqual(
            len(oleada.enemigos) + oleada.globos_pendientes,
            8,
        )

    def test_no_inicia_otra_oleada_mientras_hay_una_activa(self):
        self.partida._iniciar_oleada()
        self.partida.actualizar(0)
        oleada_activa = self.partida.oleada
        cantidad_inicial = len(oleada_activa.enemigos)

        self.partida._iniciar_oleada()

        self.assertIs(self.partida.oleada, oleada_activa)
        self.assertTrue(oleada_activa.activa)
        self.assertEqual(len(oleada_activa.enemigos), cantidad_inicial)

    def test_escape_elimina_globo_y_muestra_derrota_al_perder_ultima_vida(self):
        self.partida.vidas = 1
        self.partida._iniciar_oleada()
        self.partida.actualizar(0)
        globo = self.partida.oleada.enemigos[0]
        distancia = sum(
            pygame.Vector2(actual).distance_to(siguiente)
            for actual, siguiente in zip(
                self.partida.nivel.trayectoria,
                self.partida.nivel.trayectoria[1:],
            )
        )

        self.partida.actualizar(distancia / globo.velocidad + 0.1)

        self.assertIsInstance(self.juego.pantalla_actual, PantallaResultado)
        self.assertEqual(self.juego.pantalla_actual.resultado, "derrota")
        self.assertEqual(self.partida.vidas, 0)
        self.assertEqual(self.partida.oleada.enemigos, [])

    def test_debug_muestra_la_ruta_y_permite_probar_una_oleada_sola(self):
        self.evento_tecla(pygame.K_F3)
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.KEYDOWN,
                {"key": pygame.K_4, "mod": pygame.KMOD_SHIFT},
            )
        )
        self.assertTrue(self.partida.modo_depuracion)
        self.assertTrue(self.partida._prueba_individual)
        self.assertEqual(self.partida.oleada.numero, 4)

        self.juego.cambiar_pantalla(self.partida)
        self.partida.dibujar(self.juego.pantalla)
        self.partida._iniciar_oleada()
        self.evento_tecla(pygame.K_c)
        self.partida.actualizar(0)

        self.assertEqual(self.partida.oleadas_completadas, 0)
        self.assertEqual(self.partida.oleada.numero, 4)
        self.assertFalse(self.partida.oleada.activa)

    def test_completar_cinco_oleadas_en_debug_muestra_victoria(self):
        self.juego.cambiar_pantalla(self.partida)
        self.partida.modo_depuracion = True
        for _ in range(5):
            self.partida._iniciar_oleada()
            self.partida.oleada.completar_en_depuracion()
            self.partida.actualizar(0)

        resultado = self.juego.pantalla_actual
        self.assertIsInstance(resultado, PantallaResultado)
        self.assertEqual(resultado.resultado, "victoria")
        self.assertEqual(resultado.vidas, 20)
        self.assertEqual(resultado.puntaje, 1500)

    def test_dejar_escapar_globos_duplicando_dano_termina_en_derrota(self):
        self.juego.cambiar_pantalla(self.partida)
        for numero in range(1, 5):
            self.assertEqual(self.partida.oleada.numero, numero)
            self.partida._iniciar_oleada()
            for _ in range(600):
                self.partida.actualizar(0.1)
                if isinstance(self.juego.pantalla_actual, PantallaResultado):
                    break
                if self.partida.oleadas_completadas >= numero:
                    break
            if isinstance(self.juego.pantalla_actual, PantallaResultado):
                break
            self.assertEqual(self.partida.oleadas_completadas, numero)

        resultado = self.juego.pantalla_actual
        self.assertIsInstance(resultado, PantallaResultado)
        self.assertEqual(resultado.resultado, "derrota")
        self.assertEqual(resultado.vidas, 0)
        self.assertEqual(self.partida.oleadas_completadas, 2)

    def test_pausa_detiene_el_movimiento(self):
        self.partida._iniciar_oleada()
        self.partida.actualizar(0)
        globo = self.partida.oleada.enemigos[0]
        posicion = globo.posicion.copy()
        self.partida.pausada = True

        self.partida.actualizar(5.0)

        self.assertEqual(globo.posicion, posicion)


if __name__ == "__main__":
    unittest.main()

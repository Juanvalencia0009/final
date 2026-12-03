import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego
from src.defensor import Abelardo, Petro, Uribe
from src.efectos import EfectoImpacto, Explosion
from src.globo import Globo
from src.partida import Partida, PantallaResultado
from src.proyectil import Proyectil


class PruebasFase3(unittest.TestCase):
    def setUp(self):
        self.juego = Juego(persistir_progreso=False)
        self.partida = Partida(self.juego)

    def tearDown(self):
        pygame.quit()

    def test_defensores_tienen_estadisticas_y_recursos_escalados(self):
        datos = (
            (Abelardo, 150, 2, 140, 1.0),
            (Petro, 250, 1, 170, 0.8),
            (Uribe, 350, 1, 120, 3.0),
        )
        for clase, precio, danio, alcance, frecuencia in datos:
            defensor = clase((200, 300), self.juego.recursos)
            self.assertEqual(defensor.precio_inicial, precio)
            self.assertEqual(defensor.danio, danio)
            self.assertEqual(defensor.alcance, alcance)
            self.assertEqual(defensor.ataques_por_segundo, frecuencia)
            self.assertEqual(defensor.nivel_mejora, 1)
            self.assertEqual(defensor.sprite.get_size(), (72, 72))
        self.assertEqual(
            self.juego.recursos["sprite_proyectil_billete"].get_size(),
            (32, 32),
        )

    def test_ubicacion_rechaza_camino_obstaculos_solapamiento_y_limites(self):
        candidato = Abelardo((0, 0), self.juego.recursos)
        self.assertTrue(
            self.partida.validar_colocacion(
                (200, 300), candidato, self.partida.nivel
            )[0]
        )
        for posicion in ((450, 505), (100, 100), (15, 350)):
            self.assertFalse(
                self.partida.validar_colocacion(
                    posicion, candidato, self.partida.nivel
                )[0]
            )

        defensor = Abelardo((200, 300), self.juego.recursos)
        self.partida.defensores.append(defensor)
        self.assertFalse(
            self.partida.validar_colocacion(
                (225, 300), candidato, self.partida.nivel
            )[0]
        )

    def test_compra_deduce_monedas_solo_si_la_colocacion_es_valida(self):
        self.partida._seleccionar_defensor("abelardo")
        self.assertFalse(self.partida._intentar_colocar((450, 505)))
        self.assertEqual(self.partida.monedas, 500)
        self.assertEqual(self.partida.defensores, [])

        self.assertIsNotNone(self.partida.previsualizacion)
        valida_previa, motivo = self.partida.validar_colocacion(
            (200, 300),
            self.partida.previsualizacion,
            self.partida.nivel,
        )
        self.assertTrue(valida_previa, motivo)
        self.assertTrue(self.partida._intentar_colocar((200, 300)))
        self.assertEqual(self.partida.monedas, 350)
        self.assertEqual(len(self.partida.defensores), 1)
        self.assertEqual(
            self.partida.defensores[0].posicion,
            pygame.Vector2(200, 300),
        )

        self.partida._seleccionar_defensor("uribe")
        self.assertFalse(self.partida._intentar_colocar((200, 300)))
        self.assertEqual(self.partida.monedas, 350)
        self.assertEqual(len(self.partida.defensores), 1)

        self.partida.monedas = 100
        boton_petro = self.partida.botones_tienda["petro"]
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": boton_petro.rect.center},
            )
        )
        self.assertEqual(self.partida.defensor_seleccionado, "petro")
        self.assertFalse(self.partida._intentar_colocar((600, 450)))
        self.assertEqual(self.partida.monedas, 100)

    def test_teclas_seleccionan_y_escape_o_clic_derecho_cancelan(self):
        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_2})
        )
        self.assertEqual(self.partida.defensor_seleccionado, "petro")
        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE})
        )
        self.assertIsNone(self.partida.defensor_seleccionado)
        self.assertFalse(self.partida.pausada)

        self.partida._seleccionar_defensor("uribe")
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 3, "pos": (300, 300)},
            )
        )
        self.assertIsNone(self.partida.defensor_seleccionado)

    def test_teclas_de_defensores_siguen_disponibles_en_depuracion(self):
        self.partida.modo_depuracion = True
        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_3})
        )
        self.assertEqual(self.partida.defensor_seleccionado, "uribe")

    def test_interfaz_dibuja_previsualizacion_y_datos_de_depuracion(self):
        self.partida._seleccionar_defensor("abelardo")
        pygame.mouse.set_pos((200, 300))
        self.partida.modo_depuracion = True

        self.partida.dibujar(self.juego.pantalla)

        self.assertIsNotNone(self.partida.previsualizacion)

    def test_defensor_prioriza_globo_mas_avanzado_y_respeta_cadencia(self):
        defensor = Abelardo((250, 250), self.juego.recursos)
        ruta = ((250, 250), (500, 250))
        primero = Globo("guerrillero", ruta, self.juego.recursos)
        segundo = Globo("guerrillero", ruta, self.juego.recursos)
        primero.posicion = pygame.Vector2(250, 260)
        segundo.posicion = pygame.Vector2(250, 270)
        primero.progreso_ruta = 10
        segundo.progreso_ruta = 20
        enemigos = [primero, segundo]

        self.assertIs(defensor.detectar_enemigo(enemigos), segundo)
        self.assertIsNone(defensor.atacar_automaticamente(enemigos, 0.9))
        self.assertIs(defensor.atacar_automaticamente(enemigos, 0.11), segundo)

    def test_proyectil_sensor_destruye_una_vez_y_otorga_recompensa(self):
        globo = self._agregar_globo((250, 250))
        defensor = Abelardo((200, 250), self.juego.recursos)
        self._lanzar_proyectil(defensor, globo)

        self.partida.actualizar(0.2)

        self.assertTrue(globo.destruido)
        self.assertEqual(self.partida.globos_destruidos, 1)
        self.assertEqual(self.partida.monedas, 510)
        self.assertEqual(len(self.partida.proyectiles), 0)
        self.assertTrue(
            any(isinstance(efecto, Explosion) for efecto in self.partida.efectos)
        )

        self.partida.actualizar(0.2)
        self.assertEqual(self.partida.globos_destruidos, 1)
        self.assertEqual(self.partida.monedas, 510)

    def test_impacto_crea_destello_visual(self):
        globo = self._agregar_globo((250, 250))
        self.partida._aplicar_danio_globo(globo, 1)

        self.assertTrue(
            any(
                isinstance(efecto, EfectoImpacto)
                for efecto in self.partida.efectos
            )
        )

    def test_onda_sonica_aplica_danio_en_area(self):
        primero = self._agregar_globo((250, 250))
        segundo = Globo(
            "guerrillero",
            self.partida.nivel.trayectoria,
            self.juego.recursos,
        )
        segundo.posicion = pygame.Vector2(275, 250)
        primero.resistencia = 1
        segundo.resistencia = 1
        self.partida.oleada.enemigos.append(segundo)
        self.partida._registrar_globos()

        self._lanzar_proyectil(Petro((200, 250), self.juego.recursos), primero)
        self.partida.actualizar(0.2)

        self.assertTrue(primero.destruido)
        self.assertTrue(segundo.destruido)
        self.assertEqual(self.partida.globos_destruidos, 2)
        self.assertEqual(self.partida.monedas, 520)

    def test_pausa_detiene_ataques(self):
        globo = self._agregar_globo((250, 250))
        self.partida.defensores.append(
            Uribe((200, 250), self.juego.recursos)
        )
        self.partida.pausada = True

        self.partida.actualizar(1.0)

        self.assertEqual(globo.resistencia, 2)
        self.assertEqual(self.partida.proyectiles, [])

    def test_defensas_permiten_completar_las_cinco_oleadas(self):
        for tipo, posicion in (
            ("uribe", (200, 300)),
            ("abelardo", (600, 450)),
        ):
            self.partida._seleccionar_defensor(tipo)
            self.assertTrue(self.partida._intentar_colocar(posicion))
        self.partida._iniciar_oleada()

        for _ in range(700):
            self.partida.actualizar(0.1)
            if isinstance(self.juego.pantalla_actual, PantallaResultado):
                break
            if not self.partida.oleada.activa and not self.partida.oleada.completada:
                self.partida._iniciar_oleada()

        self.assertEqual(self.partida.oleadas_completadas, 5)
        self.assertEqual(self.juego.pantalla_actual.resultado, "victoria")
        self.assertGreater(self.partida.vidas, 0)

    def _agregar_globo(self, posicion):
        globo = Globo(
            "guerrillero",
            self.partida.nivel.trayectoria,
            self.juego.recursos,
        )
        globo.posicion = pygame.Vector2(posicion)
        self.partida.oleada.enemigos.append(globo)
        self.partida._registrar_globos()
        return globo

    def _lanzar_proyectil(self, defensor, objetivo):
        proyectil = Proyectil(
            defensor.posicion,
            objetivo,
            defensor,
            self.juego.recursos,
            self.partida._espacio,
        )
        self.partida.proyectiles.append(proyectil)
        self.partida._cuerpos_proyectil[proyectil] = (
            proyectil.cuerpo,
            proyectil.forma,
        )
        self.partida._proyectiles_por_forma[id(proyectil.forma)] = proyectil


if __name__ == "__main__":
    unittest.main()

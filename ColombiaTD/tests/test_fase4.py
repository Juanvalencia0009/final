import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego
from src.defensor import Abelardo, CONFIGURACIONES_DEFENSOR, Petro, Uribe
from src.globo import Globo
from src.partida import Partida
from src.proyectil import Proyectil


class PruebasFase4(unittest.TestCase):
    def setUp(self):
        self.juego = Juego(persistir_progreso=False)
        self.partida = Partida(self.juego)

    def tearDown(self):
        pygame.quit()

    def test_configuraciones_de_evolucion_cubren_estadisticas_y_recursos(self):
        esperados = {
            "abelardo": (
                (150, 2, 140, 1.0, "sprite_proyectil_billete"),
                (200, 4, 160, 1.5, "sprite_proyectil_fajo"),
                (400, 6, 190, 2.0, "sprite_proyectil_fajo"),
            ),
            "petro": (
                (250, 1, 170, 0.8, "sprite_proyectil_onda"),
                (300, 2, 200, 1.0, "sprite_proyectil_onda_expansiva"),
                (500, 3, 230, 1.5, "sprite_proyectil_onda_expansiva"),
            ),
            "uribe": (
                (350, 1, 120, 3.0, "sprite_proyectil_motosierra"),
                (350, 2, 140, 4.0, "sprite_proyectil_motosierra_mejorada"),
                (600, 3, 160, 5.0, "sprite_proyectil_motosierra_mejorada"),
            ),
        }
        clases = {"abelardo": Abelardo, "petro": Petro, "uribe": Uribe}

        for tipo, niveles_esperados in esperados.items():
            defensor = clases[tipo]((200, 300), self.juego.recursos)
            for indice, datos in enumerate(niveles_esperados):
                configuracion = CONFIGURACIONES_DEFENSOR[tipo]["niveles"][indice]
                precio, danio, alcance, frecuencia, proyectil = datos
                if indice == 0:
                    self.assertEqual(defensor.precio_inicial, precio)
                else:
                    self.assertEqual(
                        defensor.mejorar(),
                        configuracion["costo_mejora"],
                    )
                    self.assertEqual(configuracion["costo_mejora"], precio)
                self.assertEqual(defensor.nivel_mejora, indice + 1)
                self.assertEqual(defensor.danio, danio)
                self.assertEqual(defensor.alcance, alcance)
                self.assertEqual(defensor.ataques_por_segundo, frecuencia)
                self.assertEqual(defensor.proyectil_key, proyectil)

        self.assertEqual(
            self.juego.recursos["sprite_proyectil_fajo"].get_size(),
            (34, 34),
        )
        self.assertEqual(
            self.juego.recursos["sprite_proyectil_onda_expansiva"].get_size(),
            (42, 42),
        )
        self.assertEqual(
            self.juego.recursos[
                "sprite_proyectil_motosierra_mejorada"
            ].get_size(),
            (38, 38),
        )

    def test_mejorar_con_u_cobra_una_vez_y_bloquea_fondos_insuficientes(self):
        defensor = self._comprar("abelardo", (200, 300))
        self.assertEqual(self.partida.monedas, 350)

        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_u})
        )
        self.assertEqual(defensor.nivel_mejora, 2)
        self.assertEqual(defensor.inversion_total, 350)
        self.assertEqual(self.partida.monedas, 150)

        self.partida.dibujar(self.juego.pantalla)
        self.assertFalse(self.partida.boton_mejorar.habilitado)
        self.assertFalse(self.partida._mejorar_defensor())
        self.assertEqual(defensor.nivel_mejora, 2)
        self.assertEqual(self.partida.monedas, 150)

        self.partida.monedas = 400
        self.assertTrue(self.partida._mejorar_defensor())
        self.assertEqual(defensor.nivel_mejora, 3)
        self.assertEqual(defensor.inversion_total, 750)
        self.assertEqual(self.partida.monedas, 0)
        self.assertFalse(self.partida._mejorar_defensor())
        self.assertEqual(self.partida.monedas, 0)
        self.partida.dibujar(self.juego.pantalla)
        self.assertEqual(self.partida.boton_mejorar.texto, "Nivel máximo")
        self.assertFalse(self.partida.boton_mejorar.habilitado)

    def test_clic_selecciona_y_clic_derecho_deselecciona_defensor(self):
        defensor = self._comprar("petro", (200, 300))
        self.partida.defensor_inspeccionado = None
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": (200, 300)},
            )
        )
        self.assertIs(self.partida.defensor_inspeccionado, defensor)

        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 3, "pos": (200, 300)},
            )
        )
        self.assertIsNone(self.partida.defensor_inspeccionado)

    def test_botones_de_mejora_y_venta_funcionan_con_clic(self):
        defensor = self._comprar("abelardo", (200, 300))
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": self.partida.boton_mejorar.rect.center},
            )
        )
        self.assertEqual(defensor.nivel_mejora, 2)
        self.assertEqual(self.partida.monedas, 150)

        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": self.partida.boton_vender.rect.center},
            )
        )
        self.assertTrue(self.partida.confirmando_venta)
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {
                    "button": 1,
                    "pos": self.partida.boton_confirmar_venta.rect.center,
                },
            )
        )
        self.assertNotIn(defensor, self.partida.defensores)
        self.assertEqual(self.partida.monedas, 395)

    def test_venta_v_requiere_confirmacion_y_reembolsa_el_70_por_ciento(self):
        defensor = self._comprar("abelardo", (200, 300))
        self.assertTrue(self.partida._mejorar_defensor())
        globo = self._agregar_globo((300, 300))
        proyectil = self._crear_proyectil(defensor, globo)

        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_v})
        )
        self.assertTrue(self.partida.confirmando_venta)
        self.assertIn(defensor, self.partida.defensores)
        self.assertEqual(self.partida.monedas, 150)

        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE})
        )
        self.assertFalse(self.partida.confirmando_venta)
        self.assertIn(defensor, self.partida.defensores)

        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_v})
        )
        self.partida.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN})
        )
        self.assertNotIn(defensor, self.partida.defensores)
        self.assertEqual(self.partida.monedas, 395)
        self.assertNotIn(proyectil, self.partida.proyectiles)
        self.assertNotIn(proyectil.forma, self.partida._espacio.shapes)
        self.assertFalse(self.partida._confirmar_venta())
        self.assertEqual(self.partida.monedas, 395)

    def test_onda_de_petro_renueva_lentitud_sin_acumular_multiplicadores(self):
        petro = Petro((200, 250), self.juego.recursos)
        petro.mejorar()
        petro.mejorar()
        globo = self._agregar_globo((250, 250), "colombia")
        globo.resistencia = 6
        proyectil = self._crear_proyectil(petro, globo)

        self.partida.actualizar(0.2)

        self.assertEqual(globo.resistencia, 3)
        self.assertAlmostEqual(globo.factor_velocidad, 0.6)
        self.assertEqual(globo.ralentizacion_restante, 3.0)
        self.assertEqual(proyectil.globos_impactados, {globo})

        globo.ralentizacion_restante = 0.5
        segundo_proyectil = self._crear_proyectil(petro, globo)
        self.partida.actualizar(0.2)

        self.assertTrue(globo.destruido)
        self.assertEqual(globo.ralentizacion_restante, 3.0)
        self.assertEqual(self.partida.globos_destruidos, 1)
        self.assertNotIn(segundo_proyectil, self.partida.proyectiles)

    def test_globo_ralentizado_se_mueve_mas_lento_y_efecto_vence(self):
        globo = Globo(
            "guerrillero",
            ((0, 200), (1000, 200)),
            self.juego.recursos,
        )
        globo.aplicar_ralentizacion(0.4, 3.0)
        globo.actualizar(1.0)
        self.assertAlmostEqual(globo.progreso_ruta, 39.0)
        self.assertAlmostEqual(globo.ralentizacion_restante, 2.0)

        globo.aplicar_ralentizacion(0.4, 3.0)
        self.assertEqual(globo.ralentizacion_restante, 3.0)
        self.assertEqual(globo.factor_velocidad, 0.6)
        globo.actualizar(4.0)

        self.assertAlmostEqual(globo.progreso_ruta, 221.0)
        self.assertEqual(globo.ralentizacion_restante, 0.0)
        self.assertEqual(globo.factor_velocidad, 1.0)

    def test_abelardo_ruge_danando_a_todos_cada_ocho_segundos(self):
        abelardo = Abelardo((200, 250), self.juego.recursos)
        abelardo.mejorar()
        abelardo.mejorar()
        objetivos = [
            self._agregar_globo((250, 250)),
            self._agregar_globo((260, 250)),
        ]
        for globo in objetivos:
            globo.resistencia = 50
        self.partida.defensores.append(abelardo)

        self.partida.actualizar(8.0)

        self.assertCountEqual(
            [globo.resistencia for globo in objetivos],
            [39, 45],
        )
        self.assertEqual(abelardo.tiempo_recarga_habilidad, 8.0)
        self.assertEqual(self.partida.mensaje, "Abelardo usa Rugido.")

    def test_motosierra_legendaria_perfora_hasta_tres_globos_distintos(self):
        uribe = Uribe((200, 250), self.juego.recursos)
        uribe.mejorar()
        uribe.mejorar()
        globos = [
            self._agregar_globo((x, 250))
            for x in (250, 270, 290, 310)
        ]
        proyectil = self._crear_proyectil(uribe, globos[0])

        self.partida.actualizar(0.3)

        self.assertEqual(len(proyectil.globos_impactados), 3)
        self.assertTrue(all(globo.destruido for globo in globos[:3]))
        self.assertFalse(globos[3].destruido)
        self.assertEqual(self.partida.globos_destruidos, 3)
        self.assertEqual(self.partida.monedas, 530)
        self.assertNotIn(proyectil, self.partida.proyectiles)

    def test_bonificacion_de_oleada_y_multiplicador_x2(self):
        self.partida.oleada.iniciar()
        self.partida.oleada.completar_en_depuracion()
        self.partida._resolver_oleada()
        self.assertEqual(self.partida.monedas, 600)

        self.partida._iniciar_oleada()
        self.partida.actualizar(0.1)
        globo = self.partida.oleada.enemigos[0]
        avance_normal = globo.progreso_ruta
        self.partida.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {
                    "button": 1,
                    "pos": self.partida.boton_velocidad.rect.center,
                },
            )
        )
        self.assertEqual(self.partida.multiplicador_velocidad, 2)

        progreso_antes = globo.progreso_ruta
        self.partida.actualizar(0.1)
        avance_rapido = globo.progreso_ruta - progreso_antes
        self.assertAlmostEqual(avance_rapido, 2 * avance_normal, delta=0.01)

    def test_pausa_detiene_velocidad_y_recarga_de_habilidad(self):
        abelardo = Abelardo((200, 250), self.juego.recursos)
        abelardo.mejorar()
        abelardo.mejorar()
        globo = self._agregar_globo((250, 250))
        self.partida.defensores.append(abelardo)
        self.partida.multiplicador_velocidad = 2
        self.partida.actualizar(1.0)
        posicion = globo.posicion.copy()
        recarga = abelardo.temporizador_habilidad
        self.partida.pausada = True

        self.partida.actualizar(5.0)

        self.assertEqual(globo.posicion, posicion)
        self.assertEqual(abelardo.temporizador_habilidad, recarga)
        self.assertEqual(self.partida.proyectiles, [])

    def _comprar(self, tipo, posicion):
        self.partida._seleccionar_defensor(tipo)
        self.assertTrue(self.partida._intentar_colocar(posicion))
        return self.partida.defensor_inspeccionado

    def _agregar_globo(self, posicion, tipo="guerrillero"):
        globo = Globo(
            tipo,
            self.partida.nivel.trayectoria,
            self.juego.recursos,
        )
        globo.posicion = pygame.Vector2(posicion)
        self.partida.oleada.enemigos.append(globo)
        self.partida._registrar_globos()
        return globo

    def _crear_proyectil(self, defensor, objetivo):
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
        return proyectil


if __name__ == "__main__":
    unittest.main()

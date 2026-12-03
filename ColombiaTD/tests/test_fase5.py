import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego, guardar_nivel_desbloqueado
from src.defensor import Abelardo
from src.globo import Globo, GloboCaos, TIPOS_GLOBO
from src.oleada import Oleada
from src.pantallas import SeleccionNivel
from src.partida import Partida, PantallaResultado
from src.proyectil import Proyectil


class PruebasFase5(unittest.TestCase):
    def setUp(self):
        self.juego = Juego(persistir_progreso=False)
        self.juego.progreso = 1
        self.partida = Partida(self.juego)

    def tearDown(self):
        if hasattr(self, "partida"):
            self.partida._liberar_recursos()
        pygame.quit()

    def test_cuatro_mapas_35_oleadas_rutas_y_zonas_independientes(self):
        cantidades = (5, 8, 10, 12)
        rutas = []
        posiciones = (
            (200, 300),
            (280, 536),
            (344, 296),
            (200, 320),
        )
        for nivel, cantidad, posicion in zip(
            range(1, 5), cantidades, posiciones
        ):
            partida = Partida(self.juego, nivel)
            self.assertEqual(len(partida.nivel.oleadas), cantidad)
            self.assertEqual(partida.nivel.imagen.get_size(), (960, 720))
            candidato = Abelardo((0, 0), self.juego.recursos)
            self.assertTrue(
                partida.validar_colocacion(
                    posicion, candidato, partida.nivel
                )[0]
            )
            rutas.append(partida.nivel.trayectoria)
            self.assertEqual(partida.vidas, 20)
            self.assertEqual(partida.monedas, 500)
            partida._liberar_recursos()

        self.assertEqual(sum(cantidades), 35)
        self.assertEqual(len(set(rutas)), 4)
        tipos_programados = {
            tipo
            for configuracion in self.juego.configuraciones_niveles
            for oleada in configuracion["oleadas"]
            for tipo, cantidad_enemigos in oleada["enemigos"].items()
            if cantidad_enemigos > 0
        }
        self.assertEqual(tipos_programados, set(TIPOS_GLOBO))
        jefe = self.juego.configuraciones_niveles[3]["oleadas"][-1]
        self.assertEqual(jefe["enemigos"]["caos_nacional"], 1)
        for configuracion in self.juego.configuraciones_niveles[:3]:
            self.assertTrue(
                all(
                    "caos_nacional" not in oleada["enemigos"]
                    for oleada in configuracion["oleadas"]
                )
            )

    def test_colocacion_respeta_zonas_especificas_del_mapa(self):
        candidato = Abelardo((0, 0), self.juego.recursos)
        self.assertTrue(
            self.partida.validar_colocacion(
                (200, 300), candidato, self.partida.nivel
            )[0]
        )
        self.assertTrue(
            self.partida.validar_colocacion(
                (550, 450), candidato, self.partida.nivel
            )[0]
        )
        for posicion_bloqueada in (
            (450, 387),
            (350, 440),
            (590, 350),
            (900, 400),
        ):
            self.assertFalse(
                self.partida.validar_colocacion(
                    posicion_bloqueada, candidato, self.partida.nivel
                )[0]
            )

        partida_selva = Partida(self.juego, 2)
        self.assertTrue(
            partida_selva.validar_colocacion(
                (280, 536), candidato, partida_selva.nivel
            )[0]
        )
        for posicion_bloqueada in (
            (500, 280),
            (100, 100),
        ):
            self.assertFalse(
                partida_selva.validar_colocacion(
                    posicion_bloqueada, candidato, partida_selva.nivel
                )[0]
            )
        partida_selva._liberar_recursos()

    def test_estadisticas_sprites_originales_y_aura_no_acumulable(self):
        esperados = {
            "guerrillero": (2, 65, 10, 1),
            "eln": (3, 110, 15, 1),
            "colombia": (8, 45, 25, 2),
            "ana_lucia": (6, 70, 30, 2),
            "corrupto_premium": (20, 40, 60, 3),
            "caos_nacional": (500, 22, 500, 20),
        }
        for tipo, datos in esperados.items():
            globo = Globo(tipo, self.partida.nivel.trayectoria, self.juego.recursos)
            self.assertEqual(
                (
                    globo.resistencia,
                    globo.velocidad,
                    globo.recompensa,
                    globo.vidas_perdidas,
                ),
                datos,
            )
            self.assertGreater(globo.sprite.get_width(), 0)

        emisores = [
            self._crear_globo("ana_lucia", (200, 200)),
            self._crear_globo("ana_lucia", (250, 200)),
        ]
        cercano = self._crear_globo("eln", (220, 220))
        lejano = self._crear_globo("guerrillero", (400, 200))
        self.partida.oleada.enemigos = emisores + [cercano, lejano]

        self.partida._actualizar_aura_ana_lucia()

        self.assertEqual(cercano.factor_aura_velocidad, 1.25)
        self.assertEqual(emisores[0].factor_aura_velocidad, 1.25)
        self.assertEqual(lejano.factor_aura_velocidad, 1.0)
        cercano.posicion = pygame.Vector2(351, 200)
        self.partida._actualizar_aura_ana_lucia()
        self.assertEqual(cercano.factor_aura_velocidad, 1.0)

        emisores[1].destruido = True
        self.partida._actualizar_aura_ana_lucia()
        self.assertEqual(emisores[0].factor_aura_velocidad, 1.0)

    def test_colombia_se_divide_con_progreso_y_sin_recompensa_duplicada(self):
        globo = self._crear_globo("colombia", (310, 300))
        globo._indice_waypoint = 4
        globo.progreso_ruta = 517.5
        self.partida.oleada.enemigos.append(globo)
        self.assertTrue(globo.recibir_danio(8))

        self.partida._destruir_globo(globo)
        hijos = [
            enemigo
            for enemigo in self.partida.oleada.enemigos
            if enemigo.tipo == "guerrillero"
        ]
        self.assertEqual(len(hijos), 2)
        self.assertEqual(self.partida.monedas, 525)
        self.assertEqual(self.partida.globos_destruidos, 1)
        for hijo in hijos:
            self.assertEqual(hijo.posicion, globo.posicion)
            self.assertEqual(hijo.progreso_ruta, globo.progreso_ruta)
            self.assertEqual(hijo._indice_waypoint, globo._indice_waypoint)

        self.partida._destruir_globo(globo)
        self.assertEqual(self.partida.monedas, 525)
        self.assertEqual(self.partida.globos_destruidos, 1)

    def test_jefe_invoca_con_x2_respeta_pausa_y_no_invoca_destruido(self):
        partida = Partida(self.juego, 4)
        partida.oleada = Oleada(
            12,
            {"intervalo": 1.0, "enemigos": {"caos_nacional": 1}},
            partida.nivel,
            self.juego.recursos,
        )
        partida._iniciar_oleada()
        partida.actualizar(0)
        jefe = partida.oleada.enemigos[0]
        self.assertIsInstance(jefe, GloboCaos)
        self.assertEqual(partida.alerta_jefe_restante, 4.0)
        partida.dibujar(self.juego.pantalla)
        partida.pausada = True
        partida.actualizar(8)
        self.assertEqual(jefe.temporizador_invocacion, 0)
        self.assertEqual(len(partida.oleada.enemigos), 1)

        partida.pausada = False
        partida.multiplicador_velocidad = 2
        partida.actualizar(4)
        self.assertEqual(
            [globo.tipo for globo in partida.oleada.enemigos].count("guerrillero"),
            2,
        )
        self.assertEqual(
            [globo.tipo for globo in partida.oleada.enemigos].count("eln"),
            1,
        )
        self.assertEqual(partida.alerta_jefe_restante, 0)
        self.assertEqual(jefe.resistencia, 500)
        partida.dibujar(self.juego.pantalla)

        self.assertTrue(jefe.recibir_danio(500))
        partida._destruir_globo(jefe)
        self.assertEqual(jefe.actualizar_habilidad(16), [])
        self.assertEqual(len(partida.oleada.enemigos), 3)
        partida.dibujar(self.juego.pantalla)
        partida._liberar_recursos()

    def test_seleccion_temporal_y_herramientas_depuracion(self):
        seleccion = SeleccionNivel(self.juego)
        self.juego.cambiar_pantalla(seleccion)
        seleccion.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_F3})
        )
        seleccion.manejar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_F4})
        )
        self.assertTrue(seleccion.botones_nivel[3].habilitado)

        seleccion.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": seleccion.botones_nivel[3].rect.center},
            )
        )
        seleccion.manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": seleccion.boton_jugar.rect.center},
            )
        )
        partida = self.juego.pantalla_actual
        self.assertIsInstance(partida, Partida)
        self.assertEqual(partida.identificador_nivel, 4)
        self.assertEqual(self.juego.progreso, 1)

        partida.manejar_evento(
            pygame.event.Event(
                pygame.KEYDOWN,
                {"key": pygame.K_F12, "mod": pygame.KMOD_SHIFT},
            )
        )
        self.assertEqual(partida.oleada.numero, 12)
        self.assertTrue(partida._partida_debug)
        partida.manejar_evento(
            pygame.event.Event(
                pygame.KEYDOWN,
                {"key": pygame.K_2, "mod": pygame.KMOD_CTRL},
            )
        )
        self.assertIn("eln", [globo.tipo for globo in partida.oleada.enemigos])
        monedas = partida.monedas
        partida.manejar_evento(
            pygame.event.Event(
                pygame.KEYDOWN,
                {"key": pygame.K_PLUS, "mod": 0},
            )
        )
        self.assertEqual(partida.monedas, monedas + 500)
        partida.manejar_evento(
            pygame.event.Event(
                pygame.KEYDOWN,
                {"key": pygame.K_b, "mod": pygame.KMOD_CTRL},
            )
        )
        self.assertTrue(
            any(globo.tipo == "caos_nacional" for globo in partida.oleada.enemigos)
        )
        seleccion.dibujar(self.juego.pantalla)
        partida._liberar_recursos()

    def test_progreso_persistente_y_resultado_depuracion_sin_guardado(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "data" / "progreso.json"
            self.assertTrue(guardar_nivel_desbloqueado(ruta, 2))
            self.assertEqual(
                json.loads(ruta.read_text(encoding="utf-8"))[
                    "nivel_desbloqueado"
                ],
                2,
            )

            self.juego.persistir_progreso = True
            self.juego.ruta_progreso = ruta
            self.partida.globos_destruidos = 7
            self.partida.oleadas_completadas = 5
            self.partida._mostrar_resultado("victoria")
            resultado = self.juego.pantalla_actual
            self.assertIsInstance(resultado, PantallaResultado)
            self.assertEqual(self.juego.progreso, 2)
            self.assertEqual(resultado.nombre_nivel, "El cafetal")
            self.assertEqual(resultado.globos_destruidos, 7)
            self.assertEqual(resultado.oleadas_superadas, 5)
            self.assertTrue(resultado.boton_siguiente.habilitado)

            self.juego.progreso = 1
            guardar_nivel_desbloqueado(ruta, 1)
            self.partida = Partida(self.juego)
            self.partida._partida_debug = True
            self.partida._mostrar_resultado("victoria")
            self.assertEqual(self.juego.progreso, 1)
            self.assertEqual(
                json.loads(ruta.read_text(encoding="utf-8"))[
                    "nivel_desbloqueado"
                ],
                1,
            )
            self.assertTrue(self.juego.pantalla_actual.depuracion)

            final = Partida(self.juego, 4)
            final._partida_debug = True
            final.globos_destruidos = 100
            final.oleadas_completadas = 12
            final._mostrar_resultado("victoria")
            pantalla_final = self.juego.pantalla_actual
            self.assertTrue(pantalla_final.victoria_final)
            self.assertIn("próxima discusión", pantalla_final.mensaje_final)
            pantalla_final.dibujar(self.juego.pantalla)

    def test_reiniciar_nivel_recrea_estado_y_limpia_pymunk(self):
        globo = self._crear_globo("guerrillero", (200, 250))
        self.partida.oleada.enemigos.append(globo)
        self.partida._registrar_globos()
        defensor = Abelardo((180, 250), self.juego.recursos)
        proyectil = Proyectil(
            defensor.posicion,
            globo,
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
        self.partida.defensores.append(defensor)

        espacio_anterior = self.partida._espacio
        self.partida._liberar_recursos()
        self.assertEqual(len(espacio_anterior.shapes), 0)
        self.assertEqual(self.partida.proyectiles, [])
        self.assertEqual(self.partida.defensores, [])

        nueva = Partida(self.juego, 2)
        self.assertEqual(nueva.vidas, 20)
        self.assertEqual(nueva.monedas, 500)
        self.assertEqual(nueva.oleada.numero, 1)
        self.assertEqual(nueva.globos_destruidos, 0)
        self.assertEqual(nueva.defensores, [])
        self.assertEqual(nueva.proyectiles, [])
        self.assertIsNot(nueva._espacio, espacio_anterior)
        nueva._liberar_recursos()

    def test_estrategia_razonable_completa_los_cuatro_niveles_y_el_jefe(self):
        escenarios = {
            1: (
                (("abelardo", (200, 300)), ("uribe", (550, 450))),
                {2: ("abelardo", (384, 288)), 3: ("abelardo", (625, 445))},
            ),
            2: (
                (("abelardo", (720, 424)), ("uribe", (280, 536))),
                {2: ("abelardo", (768, 304))},
            ),
            3: (
                (("abelardo", (344, 296)), ("uribe", (145, 300))),
                {2: ("abelardo", (720, 320))},
            ),
            4: (
                (("abelardo", (345, 265)), ("uribe", (685, 585))),
                {
                    2: ("abelardo", (200, 320)),
                    3: ("abelardo", (820, 325)),
                },
            ),
        }

        for nivel, (iniciales, refuerzos) in escenarios.items():
            partida = Partida(self.juego, nivel)
            self.juego.cambiar_pantalla(partida)
            partida.multiplicador_velocidad = 2
            for tipo, posicion in iniciales:
                partida._seleccionar_defensor(tipo)
                self.assertTrue(partida._intentar_colocar(posicion))

            for numero_oleada in range(1, len(partida.nivel.oleadas) + 1):
                if numero_oleada in refuerzos:
                    tipo, posicion = refuerzos[numero_oleada]
                    partida._seleccionar_defensor(tipo)
                    if partida.monedas >= partida.previsualizacion.precio_inicial:
                        self.assertTrue(partida._intentar_colocar(posicion))

                while True:
                    mejora = next(
                        (
                            defensor
                            for defensor in partida.defensores
                            if defensor.costo_siguiente_mejora is not None
                            and partida.monedas >= defensor.costo_siguiente_mejora
                        ),
                        None,
                    )
                    if mejora is None:
                        break
                    partida.defensor_inspeccionado = mejora
                    self.assertTrue(partida._mejorar_defensor())

                partida._iniciar_oleada()
                for _ in range(5000):
                    partida.actualizar(0.1)
                    if (
                        isinstance(self.juego.pantalla_actual, PantallaResultado)
                        or partida.oleadas_completadas >= numero_oleada
                    ):
                        break

                self.assertEqual(partida.oleadas_completadas, numero_oleada)
                resultado = self.juego.pantalla_actual
                if numero_oleada < len(partida.nivel.oleadas):
                    self.assertNotIsInstance(resultado, PantallaResultado)
                else:
                    self.assertIsInstance(resultado, PantallaResultado)
                    self.assertEqual(resultado.resultado, "victoria")
                    self.assertGreater(resultado.vidas, 0)
                    if nivel == 4:
                        self.assertTrue(resultado.victoria_final)
                        self.assertEqual(self.juego.progreso, 4)
                    break

    def _crear_globo(self, tipo, posicion):
        globo = Globo(tipo, self.partida.nivel.trayectoria, self.juego.recursos)
        globo.posicion = pygame.Vector2(posicion)
        return globo


if __name__ == "__main__":
    unittest.main()

import os
import struct
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Juego
from src.defensor import Abelardo
from src.partida import Partida
from tools.editor_mascaras import EditorMascaras


ROOT = Path(__file__).resolve().parents[1]
MAPAS = ("cafetal", "selva", "bogota", "capitolio")


class PruebasMascarasColocacion(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.juego = Juego(persistir_progreso=False)

    def tearDown(self):
        pygame.quit()

    def test_mascaras_son_rgb_binarias_y_coinciden_con_su_mapa(self):
        puntos_validos = (
            (200, 300),
            (280, 536),
            (344, 296),
            (200, 320),
        )
        punto_prohibido = (100, 100)
        for indice, nombre in enumerate(MAPAS, start=1):
            ruta_mascara = ROOT / "assets" / "mascaras" / f"{nombre}_mask.png"
            datos = ruta_mascara.read_bytes()
            self.assertEqual(datos[25], 2, f"{nombre}: debe ser PNG RGB")
            self.assertEqual(struct.unpack(">II", datos[16:24]), (960, 720))

            partida = Partida(self.juego, indice)
            self.assertEqual(
                partida.nivel.imagen_mascara.get_size(),
                partida.nivel.imagen.get_size(),
            )
            permitida = pygame.mask.from_threshold(
                partida.nivel.imagen_mascara,
                (255, 255, 255),
                (1, 1, 1),
            )
            prohibida = pygame.mask.from_threshold(
                partida.nivel.imagen_mascara,
                (0, 0, 0),
                (1, 1, 1),
            )
            self.assertEqual(
                permitida.count() + prohibida.count(),
                960 * 720,
                f"{nombre}: hay píxeles que no son negro o blanco puros",
            )
            self.assertTrue(
                partida.nivel.validar_huella(puntos_validos[indice - 1], 18)[0],
                f"{nombre}: rechaza una zona libre de referencia",
            )
            punto_camino = partida.nivel.trayectoria[
                len(partida.nivel.trayectoria) // 2
            ]
            self.assertFalse(
                partida.nivel.validar_huella(punto_camino, 18)[0],
                f"{nombre}: permite colocar sobre la trayectoria",
            )
            self.assertFalse(
                partida.nivel.validar_huella(
                    punto_prohibido, 18
                )[0],
                f"{nombre}: permite colocar en una zona prohibida de referencia",
            )
            partida._liberar_recursos()

    def test_validacion_central_distingue_bordes_saldo_y_otros_defensores(self):
        partida = Partida(self.juego, 1)
        candidato = Abelardo((0, 0), self.juego.recursos)
        valida, motivo = partida.validar_colocacion(
            (200, 300), candidato, partida.nivel
        )
        self.assertTrue(valida, motivo)

        valida, motivo = partida.validar_colocacion(
            (0, 300), candidato, partida.nivel
        )
        self.assertFalse(valida)
        self.assertEqual(motivo, "Fuera del mapa.")

        partida.defensores.append(
            Abelardo((200, 300), self.juego.recursos)
        )
        valida, motivo = partida.validar_colocacion(
            (225, 300), candidato, partida.nivel
        )
        self.assertFalse(valida)
        self.assertEqual(motivo, "Otro defensor ocupa la posición.")

        partida.monedas = 0
        valida, motivo = partida.validar_colocacion(
            (600, 450), candidato, partida.nivel
        )
        self.assertFalse(valida)
        self.assertEqual(motivo, "Monedas insuficientes.")
        partida._liberar_recursos()

    def test_conversion_de_ventana_y_bandas_mantiene_el_mapa_alineado(self):
        self.assertEqual(
            self.juego.posicion_a_logica((800, 600), (1600, 1200)),
            (640, 360),
        )
        self.assertEqual(
            self.juego.posicion_a_logica((800, 100), (1600, 1200)),
            (-1, -1),
        )
        self.assertEqual(
            self.juego.posicion_a_logica((959, 719), (1280, 720)),
            (959, 719),
        )
        self.juego.procesar_evento(
            pygame.event.Event(
                pygame.VIDEORESIZE,
                {"w": 1600, "h": 1200, "size": (1600, 1200)},
            )
        )
        self.assertEqual(
            self.juego.posicion_a_logica((800, 600)),
            (640, 360),
        )
        self.juego.procesar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_F11})
        )
        self.assertTrue(self.juego.pantalla_completa)
        self.juego.procesar_evento(
            pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_F11})
        )
        self.assertFalse(self.juego.pantalla_completa)

    def test_editor_usa_coordenadas_originales_y_prueba_la_huella(self):
        editor = EditorMascaras()
        rectangulo = editor._mapa_en_pantalla()
        centro_pantalla = rectangulo.center
        self.assertEqual(
            editor._a_coordenadas_mapa(centro_pantalla),
            (480, 360),
        )
        self.assertTrue(editor._probar_posicion((200, 300)))

        centro_mapa = (
            rectangulo.x + round(480 * rectangulo.width / 960),
            rectangulo.y + round(360 * rectangulo.height / 720),
        )
        original = editor.mascara.get_at((480, 360))[:3]
        editor._manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"button": 1, "pos": centro_mapa},
            )
        )
        editor._manejar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONUP,
                {"button": 1, "pos": centro_mapa},
            )
        )
        self.assertEqual(
            editor.mascara.get_at((480, 360))[:3],
            (255, 255, 255),
        )
        editor.deshacer()
        self.assertEqual(editor.mascara.get_at((480, 360))[:3], original)
        editor._dibujar()


if __name__ == "__main__":
    unittest.main()

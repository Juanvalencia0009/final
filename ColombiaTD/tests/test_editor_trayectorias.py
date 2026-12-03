import json
import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tools.editor_trayectorias import EditorTrayectorias


class PruebasEditorTrayectorias(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.editor = EditorTrayectorias()

    def tearDown(self):
        pygame.quit()

    def test_insertar_eliminar_y_deshacer_waypoints(self):
        puntos = self.editor.estado["puntos"]
        originales = puntos.copy()

        self.editor.insertar_waypoint(0, (35, 250))
        self.assertEqual(len(self.editor.estado["puntos"]), len(originales) + 1)
        self.assertEqual(self.editor.estado["puntos"][1], (35, 250))

        self.editor.deshacer()
        self.assertEqual(self.editor.estado["puntos"], originales)
        self.assertFalse(self.editor.eliminar_waypoint(0))
        self.assertTrue(self.editor.eliminar_waypoint(1))
        self.assertEqual(len(self.editor.estado["puntos"]), len(originales) - 1)

    def test_inicio_y_salida_se_mueven_por_el_mapa_y_quedan_limitados(self):
        puntos = self.editor.estado["puntos"]
        ancho = self.editor.estado["configuracion"]["ancho"]
        alto = self.editor.estado["configuracion"]["alto"]
        self.editor.mover_waypoint(0, (180, 300))
        self.editor.mover_waypoint(len(puntos) - 1, (500, 300))
        self.assertEqual(self.editor.estado["puntos"][0], (180, 300))
        self.assertEqual(self.editor.estado["puntos"][-1], (500, 300))

        self.editor.mover_waypoint(len(puntos) - 1, (ancho + 50, -20))
        self.assertEqual(self.editor.estado["puntos"][-1], (ancho, 0))

        rectangulo = self.editor._rect_mapa()
        self.assertEqual(
            self.editor._a_mapa(
                (rectangulo.right + 100, rectangulo.bottom + 100),
                recortar=True,
            ),
            (ancho, alto - 1),
        )

    def test_guardar_persistiendo_solo_la_trayectoria(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = os.path.join(directorio, "nivel.json")
            estado = self.editor.estado
            estado["ruta_json"] = type(estado["ruta_json"])(ruta)
            self.editor.insertar_waypoint(0, (35, 250))
            self.editor.guardar()

            with open(ruta, encoding="utf-8") as archivo:
                guardado = json.load(archivo)
            self.assertEqual(
                guardado["trayectoria"],
                [list(punto) for punto in self.editor.estado["puntos"]],
            )
            self.assertEqual(
                guardado["oleadas"],
                estado["configuracion"]["oleadas"],
            )
            self.assertFalse(estado["sucio"])


if __name__ == "__main__":
    unittest.main()

"""Editor visual de las trayectorias de globos de Colombia TD."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pygame


RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO_NIVELES = RAIZ / "niveles"
NIVELES = tuple(f"nivel_{numero}.json" for numero in range(1, 5))
COLOR_RUTA = (35, 225, 255)
COLOR_PUNTO = (255, 220, 70)


class EditorTrayectorias:
    """Permite modificar waypoints en las coordenadas originales del mapa."""

    def __init__(self) -> None:
        pygame.init()
        self.ventana = pygame.display.set_mode((1320, 900), pygame.RESIZABLE)
        pygame.display.set_caption("Colombia TD - Editor de trayectorias")
        self.reloj = pygame.time.Clock()
        self.fuente = pygame.font.Font(None, 27)
        self.fuente_pequena = pygame.font.Font(None, 21)
        self.estados = [self._cargar_estado(nombre) for nombre in NIVELES]
        self.indice_nivel = 0
        self.zoom = 1.0
        self.desplazamiento = pygame.Vector2(0, 0)
        self.punto_seleccionado: int | None = None
        self.arrastrando = False
        self.desplazando = False
        self.ultimo_raton = (0, 0)
        self.mensaje = "Arrastra puntos; Mayús+clic agrega y clic derecho elimina."
        self.ejecutando = True

    @property
    def estado(self) -> dict[str, Any]:
        return self.estados[self.indice_nivel]

    def _cargar_estado(self, nombre_archivo: str) -> dict[str, Any]:
        ruta_json = ARCHIVO_NIVELES / nombre_archivo
        with ruta_json.open(encoding="utf-8") as archivo:
            configuracion = json.load(archivo)
        imagen = pygame.image.load(str(RAIZ / configuracion["mapa"])).convert()
        tamano = (configuracion["ancho"], configuracion["alto"])
        if imagen.get_size() != tamano:
            raise ValueError(
                f"{configuracion['nombre']}: el mapa mide {imagen.get_size()}, "
                f"pero la configuración indica {tamano}."
            )
        return {
            "ruta_json": ruta_json,
            "configuracion": configuracion,
            "imagen": imagen,
            "puntos": [tuple(punto) for punto in configuracion["trayectoria"]],
            "historial": [],
            "sucio": False,
        }

    def _area_mapa(self) -> pygame.Rect:
        ancho, alto = self.ventana.get_size()
        return pygame.Rect(18, 78, max(100, ancho - 330), max(100, alto - 115))

    def _rect_mapa(self) -> pygame.Rect:
        area = self._area_mapa()
        ancho, alto = self.estado["imagen"].get_size()
        escala = min(area.width / ancho, area.height / alto) * self.zoom
        renderizado = (round(ancho * escala), round(alto * escala))
        centro_x = area.centerx + round(self.desplazamiento.x)
        centro_y = area.centery + round(self.desplazamiento.y)
        return pygame.Rect(0, 0, *renderizado).move(
            centro_x - renderizado[0] // 2,
            centro_y - renderizado[1] // 2,
        )

    def _a_mapa(
        self, posicion: tuple[int, int], recortar: bool = False
    ) -> tuple[int, int] | None:
        rectangulo = self._rect_mapa()
        if not recortar and not rectangulo.collidepoint(posicion):
            return None
        ancho, alto = self.estado["imagen"].get_size()
        x = round((posicion[0] - rectangulo.x) * ancho / rectangulo.width)
        y = round((posicion[1] - rectangulo.y) * alto / rectangulo.height)
        return min(ancho, max(0, x)), min(alto - 1, max(0, y))

    def _a_pantalla(self, punto: tuple[int, int]) -> tuple[int, int]:
        rectangulo = self._rect_mapa()
        ancho, alto = self.estado["imagen"].get_size()
        return (
            rectangulo.x + round(punto[0] * rectangulo.width / ancho),
            rectangulo.y + round(punto[1] * rectangulo.height / alto),
        )

    def _cercano(self, posicion: tuple[int, int]) -> int | None:
        candidato: int | None = None
        distancia_minima = 14 * 14
        for indice, punto in enumerate(self.estado["puntos"]):
            pantalla = self._a_pantalla(punto)
            distancia = (pantalla[0] - posicion[0]) ** 2 + (
                pantalla[1] - posicion[1]
            ) ** 2
            if distancia <= distancia_minima:
                candidato = indice
                distancia_minima = distancia
        return candidato

    def _guardar_historial(self) -> None:
        historial = self.estado["historial"]
        historial.append(self.estado["puntos"].copy())
        if len(historial) > 50:
            historial.pop(0)

    def insertar_waypoint(self, indice: int, punto: tuple[int, int]) -> None:
        """Inserta el punto después del segmento seleccionado."""
        self._guardar_historial()
        x = min(self.estado["configuracion"]["ancho"], max(0, int(punto[0])))
        y = min(self.estado["configuracion"]["alto"] - 1, max(0, int(punto[1])))
        self.estado["puntos"].insert(indice + 1, (x, y))
        self.estado["sucio"] = True

    def eliminar_waypoint(self, indice: int) -> bool:
        """El inicio y la salida se conservan para mantener los extremos del camino."""
        puntos = self.estado["puntos"]
        if indice <= 0 or indice >= len(puntos) - 1:
            self.mensaje = "No se puede eliminar el inicio ni la salida."
            return False
        self._guardar_historial()
        puntos.pop(indice)
        self.estado["sucio"] = True
        return True

    def mover_waypoint(self, indice: int, punto: tuple[int, int]) -> None:
        puntos = self.estado["puntos"]
        ancho = self.estado["configuracion"]["ancho"]
        alto = self.estado["configuracion"]["alto"]
        x = min(ancho, max(0, int(punto[0])))
        y = min(alto - 1, max(0, int(punto[1])))
        puntos[indice] = (x, y)
        self.estado["sucio"] = True

    def _insertar_en_segmento(self, posicion: tuple[int, int]) -> None:
        punto = self._a_mapa(posicion)
        if punto is None:
            return
        puntos_pantalla = [self._a_pantalla(p) for p in self.estado["puntos"]]
        indice_segmento = 0
        distancia_minima = float("inf")
        px, py = posicion
        for indice, (inicio, fin) in enumerate(
            zip(puntos_pantalla, puntos_pantalla[1:])
        ):
            ax, ay = inicio
            bx, by = fin
            dx, dy = bx - ax, by - ay
            longitud_cuadrada = dx * dx + dy * dy
            proporcion = (
                0.0
                if longitud_cuadrada == 0
                else max(
                    0.0,
                    min(1.0, ((px - ax) * dx + (py - ay) * dy) / longitud_cuadrada),
                )
            )
            distancia = (px - ax - proporcion * dx) ** 2 + (
                py - ay - proporcion * dy
            ) ** 2
            if distancia < distancia_minima:
                distancia_minima = distancia
                indice_segmento = indice
        self.insertar_waypoint(indice_segmento, punto)
        self.punto_seleccionado = indice_segmento + 1
        self.mensaje = f"Waypoint {indice_segmento + 2} agregado."

    def guardar(self) -> None:
        estado = self.estado
        configuracion = estado["configuracion"]
        configuracion["trayectoria"] = [list(punto) for punto in estado["puntos"]]
        ruta = estado["ruta_json"]
        temporal = ruta.with_suffix(ruta.suffix + ".tmp")
        try:
            with temporal.open("w", encoding="utf-8") as archivo:
                json.dump(configuracion, archivo, ensure_ascii=False, indent=2)
                archivo.write("\n")
            os.replace(temporal, ruta)
        except OSError as error:
            self.mensaje = f"No se pudo guardar: {error}"
            return
        estado["sucio"] = False
        estado["historial"].clear()
        self.mensaje = f"Guardada: {ruta.name}"

    def deshacer(self) -> None:
        historial = self.estado["historial"]
        if historial:
            self.estado["puntos"] = historial.pop()
            self.estado["sucio"] = True
            self.punto_seleccionado = None
            self.mensaje = "Último cambio deshecho."
        else:
            self.mensaje = "No hay cambios para deshacer."

    def _procesar_eventos(self) -> None:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.ejecutando = False
            elif evento.type == pygame.VIDEORESIZE:
                self.ventana = pygame.display.set_mode(
                    evento.size, pygame.RESIZABLE
                )
            elif evento.type == pygame.MOUSEWHEEL:
                self.zoom = max(0.65, min(3.0, self.zoom * (1.12 ** evento.y)))
            elif evento.type == pygame.MOUSEBUTTONDOWN:
                if evento.button == 1:
                    mods = pygame.key.get_mods()
                    if mods & pygame.KMOD_SHIFT:
                        self._insertar_en_segmento(evento.pos)
                    else:
                        self.punto_seleccionado = self._cercano(evento.pos)
                        self.arrastrando = self.punto_seleccionado is not None
                        if self.arrastrando:
                            self._guardar_historial()
                elif evento.button == 3:
                    indice = self._cercano(evento.pos)
                    if indice is not None:
                        self.eliminar_waypoint(indice)
                elif evento.button == 2:
                    self.desplazando = True
                    self.ultimo_raton = evento.pos
            elif evento.type == pygame.MOUSEBUTTONUP:
                if evento.button == 1:
                    self.arrastrando = False
                elif evento.button == 2:
                    self.desplazando = False
            elif evento.type == pygame.MOUSEMOTION:
                if self.arrastrando and self.punto_seleccionado is not None:
                    punto = self._a_mapa(evento.pos, recortar=True)
                    if punto is not None:
                        self.mover_waypoint(self.punto_seleccionado, punto)
                elif self.desplazando:
                    actual = evento.pos
                    self.desplazamiento.x += actual[0] - self.ultimo_raton[0]
                    self.desplazamiento.y += actual[1] - self.ultimo_raton[1]
                    self.ultimo_raton = actual
            elif evento.type == pygame.KEYDOWN:
                mods = pygame.key.get_mods()
                if evento.key == pygame.K_ESCAPE:
                    self.ejecutando = False
                elif evento.key == pygame.K_TAB:
                    self._cambiar_nivel((self.indice_nivel + 1) % len(NIVELES))
                elif pygame.K_1 <= evento.key <= pygame.K_4:
                    self._cambiar_nivel(evento.key - pygame.K_1)
                elif evento.key == pygame.K_s and mods & pygame.KMOD_CTRL:
                    self.guardar()
                elif evento.key == pygame.K_z and mods & pygame.KMOD_CTRL:
                    self.deshacer()
                elif evento.key == pygame.K_r:
                    self._recargar_nivel()

    def _cambiar_nivel(self, indice: int) -> None:
        self.indice_nivel = indice
        self.zoom = 1.0
        self.desplazamiento.update(0, 0)
        self.punto_seleccionado = None
        self.mensaje = "Cambios sin guardar." if self.estado["sucio"] else "Nivel cargado."

    def _recargar_nivel(self) -> None:
        nombre = NIVELES[self.indice_nivel]
        self.estados[self.indice_nivel] = self._cargar_estado(nombre)
        self.punto_seleccionado = None
        self.mensaje = "Cambios locales descartados; se recargó el JSON."

    def _dibujar(self) -> None:
        self.ventana.fill((17, 29, 34))
        estado = self.estado
        rectangulo = self._rect_mapa()
        imagen = pygame.transform.smoothscale(estado["imagen"], rectangulo.size)
        self.ventana.blit(imagen, rectangulo)
        puntos_pantalla = [self._a_pantalla(p) for p in estado["puntos"]]
        if len(puntos_pantalla) >= 2:
            pygame.draw.lines(self.ventana, COLOR_RUTA, False, puntos_pantalla, 4)
        for indice, posicion in enumerate(puntos_pantalla):
            if indice == 0:
                color = (70, 235, 115)
            elif indice == len(puntos_pantalla) - 1:
                color = (255, 90, 80)
            else:
                color = COLOR_PUNTO
            radio = 9 if indice == self.punto_seleccionado else 6
            pygame.draw.circle(self.ventana, (15, 25, 30), posicion, radio + 3)
            pygame.draw.circle(self.ventana, color, posicion, radio)
            etiqueta = self.fuente_pequena.render(str(indice), True, (10, 15, 15))
            self.ventana.blit(etiqueta, (posicion[0] + 8, posicion[1] - 18))

        panel_x = self._area_mapa().right + 18
        nombre = estado["configuracion"]["nombre"]
        lineas = [
            f"{nombre}{' *' if estado['sucio'] else ''}",
            f"Waypoints: {len(estado['puntos'])}",
            f"Zoom: {self.zoom:.1f}x",
            "",
            "Arrastra un punto: mover",
            "Mayús + clic: insertar",
            "Clic derecho: eliminar",
            "Rueda: acercar/alejar",
            "Botón central: desplazar",
            "1-4 / Tab: cambiar mapa",
            "Ctrl+Z: deshacer",
            "Ctrl+S: guardar JSON",
            "R: descartar y recargar",
            "Esc: salir",
            "",
            self.mensaje,
        ]
        y = 90
        for indice, linea in enumerate(lineas):
            fuente = self.fuente if indice == 0 else self.fuente_pequena
            color = (255, 221, 100) if indice == 0 else (236, 241, 238)
            if linea == "Cambios sin guardar.":
                color = (255, 175, 70)
            texto = fuente.render(linea, True, color)
            self.ventana.blit(texto, (panel_x, y))
            y += 34 if indice == 0 else 27
        pygame.display.flip()

    def ejecutar(self) -> None:
        while self.ejecutando:
            self._procesar_eventos()
            self._dibujar()
            self.reloj.tick(60)
        pygame.quit()


if __name__ == "__main__":
    EditorTrayectorias().ejecutar()
